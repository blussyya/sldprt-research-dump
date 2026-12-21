"""Check a short external object against the exact numbered archive registry."""
from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json
import lzma
import re
import struct
import sys

S=Path(sys.argv[1])
mode=sys.argv[2]
assert mode in ('original','net')
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import EXTERNAL,PARENT,read
from references import tag
from manager import headers

W=defaultdict(list)
for r in json.load(open(S/f'EXP2036/{mode}.json'))['rows']:
    W[r[0],r[1]].append(r)
T={int(r['i']):r for r in map(json.loads,open(sys.argv[3]))} if mode=='original' else {}
D={(r[0],r[1],r[3]):r for r in json.load(gzip.open(S/'EXP330/ranges.json.gz'))}
E={tuple(x[:4]):x for x in json.load(gzip.open(S/'EXP759/original-config-closures.json.gz'))}
P=defaultdict(list)
for h,i,r in json.load(lzma.open(S/'EXP567/original-ranges.json.xz')):
    if h=='118a3cb0' and len(r)==14:
        assert r[8][2]=='namingShortTag' and r[12][2]=='namingFeatureId'
        P[h,i].append((r[8][0],r[12][0]))
counts=Counter()
out=[]
errors=(ValueError,IndexError,AssertionError,UnicodeError,struct.error)
def body(b,u,z,code):
    try:
        H,V,p,L,a,e,t=read(b[:z],u+2,code)
        R=[tag(b,h[0],z)[1] for h in H]
        if not (0x8000<=struct.unpack_from('<H',b,u)[0]<0xffff and len(R)==2 and all(
            x[2]=='reference' and 0<x[3]<32767 for x in R) and not V and t and t.isprintable()):
            return None
        return H,p,L,a,e,t
    except errors:
        return None

for line in sys.stdin:
    h,code,X=json.loads(line)
    streams={name:(i,b64decode(raw)) for i,name,raw in X}
    hdr=next((b for n,(i,b) in streams.items() if n.endswith('CMgrHdr2')),None)
    for name,(i,b) in streams.items():
        if (h,i) not in W:continue
        for q in W.pop((h,i)):
            _,_,c,a,z,u,digest,*_=q
            assert c==code and digest==sha256(b).hexdigest()
            cfgname=name.removesuffix('-ResolvedFeatures')
            cfg=int(cfgname.rsplit('-',1)[1])
            q0=body(b,u+46,z,c)
            controls=[body(b,u+46+d,z,c) is not None for d in (-4,-2,2,4)]
            counts['nestedWindows']+=1
            counts['bodyRead']+=bool(q0)
            counts['shiftedBodyPass']+=sum(controls)
            counts['literalExtDeclarations']+=b.count(EXTERNAL)
            counts['literalFrDeclarations']+=b.count(PARENT)
            if not q0:
                out.append([h,i,c,cfg,u,None,controls])
                continue
            H,p,L,j,k,config=q0
            counts['twoDistinctReferenceWords']+=b[H[0][0]:H[0][1]]!=b[H[1][0]:H[1][1]]
            assert p==u+52
            if c==9000:
                assert L==[[u+59,u+63]] and j==u+80 and b[u+59:u+63]==bytes.fromhex('fffeff00')
            if mode=='net':
                out.append([h,i,c,cfg,u,[p,L,j,k],controls])
                continue
            v=T.pop(i)
            assert v['cfg']==cfgname and v['at']==u+44 and v['d']==h[:8] and v['scopeEnds']
            assert v['inheritedCheck']==[True,True,'moNodeName_c','moUnitComponent_c']
            assert v['extClass']=='moExtObject_c' and v['handleClasses']==['moCStringHandle_c','moCStringHandle_c']
            assert not v['frClass'] and v['handleDistinct'] and not any(v['shifts'])
            assert all(x<struct.unpack_from('<I',b)[0] for x in [v['classes'][0],*v['handleIndices']])
            assert v['classes'][1]>=struct.unpack_from('<I',b)[0]
            ci,cb=streams[cfgname]
            old=E[h[:8],ci,i,c]
            assert old[4]==len(cb) and old[5]==struct.unpack_from('<I',b)[0]
            (anchor,object_end),=v['sameHandles']
            typed=D[h,ci,anchor]
            assert typed[0]==h and typed[2]==c and typed[-1]+12==object_end
            assert cb[anchor:typed[4]]==EXTERNAL
            doc=read(cb,typed[4],c)
            assert doc[-2]==typed[-1]
            (literal_fr,)=re.finditer(re.escape(PARENT),b[:u])
            independent=body(b,literal_fr.end(),u,c)
            assert independent is not None
            other_end=independent[-2]
            same_six=b[literal_fr.end():literal_fr.end()+6]==b[u+46:u+52]
            assert same_six and independent[-1]!=config
            copy_controls=[b[literal_fr.end():literal_fr.end()+6]==b[u+46+d:u+52+d] for d in (-4,-2,2,4)]
            assert not any(copy_controls)
            counts['sameSixBytesInEarlierLiteralRFParent']+=1
            counts['shiftedRFChildCopy']+=sum(copy_controls)
            rf_pairs={(struct.unpack_from('<2I',b,at),pos) for pos,at in P[h[:8],i] if not a<=pos<z}
            leads=[pos for pos,_ in P[h[:8],i] if not a<=pos<z and b[pos:pos+6]==b[u+40:u+46]]
            counts['independentRegistryJoins']+=1
            counts['independentSameOrderedLiteralHandles']+=1
            counts['firstSixNamedLeadCopies']+=len(leads)
            counts['windowsWithNamedLeadCopy']+=bool(leads)
            counts['knownParentFrClass']+=bool(v['frClass'])
            counts['knownLaterNameTuple']+=bool(any(struct.unpack_from('<2I',b,k+12)==x for x,_ in rf_pairs))
            assert hdr is not None
            cfgrows=headers(hdr,c)[0]
            counts['numberedHeaderRowPresent']+=any(x[4]==cfg for x in cfgrows)
            owned=[x[4] for x in cfgrows if x[6]==config]
            assert not owned and doc[-1]!=config
            counts['matchesNumberedHeaderName']+=cfg in owned
            counts['matchesSiblingHeaderName']+=any(x!=cfg for x in owned)
            counts['matchesPairedLiteralConfig']+=doc[-1]==config
            counts['emptyInlineStringCopy']+=b[L[0][0]:L[0][1]]==cb[doc[3][0][0]:doc[3][0][1]]
            counts['earlierSameBody']+=b[u+46:k] in b[:u]
            counts['laterSameBody']+=b[u+46:k] in b[z:]
            out.append([h,i,c,cfg,u,[u+46,u+48,u+50,u+52],controls,
                        [ci,anchor,object_end],[p,L,j,k],len(leads),v['inheritedCheck'],
                        v['shifts'],[doc[-1]==config,bool(owned)],sha256(cb).hexdigest(),
                        [literal_fr.start(),literal_fr.end(),other_end,copy_controls]])
assert not W and not T
print(json.dumps(dict(mode=mode,counts=dict(counts),rows=sorted(out)),sort_keys=True,separators=(',',':')))
