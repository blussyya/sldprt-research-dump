import base64
from collections import Counter,defaultdict
import json,lzma,re,struct,sys,zlib
from pathlib import Path
from xml.etree import ElementTree as ET

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP191'))
from manager import headers, NODE, string, manager
sys.path.insert(0,str(S/'EXP198'))
from appearance import V, U, prefix
mode=sys.argv[2]
scope=json.load(lzma.open(sys.argv[3]))['rows']
widths={r[4]-r[3]for r in scope}
orig=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
net={r['h']for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']if r['group']=='net'}
assert not orig&net and len(net)==1000
W=defaultdict(list)
if mode=='original':
    for h,i,c,a,z,_,_,n,*_ in scope:W[h,i].append((c,a,z,n))
PART=bytes.fromhex('ffff01000800')+b'moPart_c'
GUID=bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
NS='{http://www.solidworks.com/sw2003/schema}'
shift=(-4,-2,2,4)
C=Counter(); R=[]; seen=set(); parts=set(); codes=set(); keys=Counter()
def xml(b,n):
    if n.lower().endswith('__zlb'):
        assert b.startswith(GUID)
        p=16; out=bytearray()
        while p+8<=len(b):
            u,c=struct.unpack_from('<II',b,p);p+=8
            if u==c==0:
                assert p==len(b);break
            assert 0<u<16<<20 and 0<c<=len(b)-p and len(out)+u<=16<<20
            t=zlib.decompressobj(); x=t.decompress(b[p:p+c],u+1);p+=c
            assert len(x)==u and t.eof and not t.unused_data and not t.unconsumed_tail
            out.extend(x)
        else:raise ValueError('unclosed')
        b=out
    assert b'<!DOCTYPE' not in b.upper()
    return ET.fromstring(b)
def U32(b,p):return struct.unpack_from('<I',b,p)[0]
def cfgroot(b,a,z):
    if a<0 or z-a<42 or not b.startswith(NODE,a+8) or not b.startswith(b'\xff\xfe\xff',a+26):return
    try:
        p,n=string(b,a+26)
        if not n or not n.isprintable() or p+24!=z or not b.startswith(V,z):return
        if b[p+16:p+20]!=b'\xff\xfe\xff\x00':return
        e,t=string(b,p+16)
        if t or e!=p+20:return
        e0=b.index(U,z+len(V));prefix(b,z+len(V),e0)
        return p,n
    except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):return
for h,c,rs,history in map(json.loads,sys.stdin):
    assert h not in seen and h in (orig if mode=='original' else net)
    seen.add(h)
    ds={n.split('/')[-1].lower():base64.b64decode(v,validate=True) for i,n,v in rs}
    hw={};cm={};models={}
    try:hw={r[4]:r[6:8] for r in headers(ds['cmgrhdr2'],c)[0]}
    except (KeyError,AssertionError,ValueError,struct.error,IndexError):pass
    try:cm={r[3]:r[4] for r in manager(ds['cmgr'])}
    except (KeyError,AssertionError,ValueError,struct.error,IndexError):pass
    fx=[(n,v)for n,v in ds.items() if n in ('features','features__zlb')]
    if len(fx)==1:
        try:
            k,v=fx[0];root=xml(v,k)
            assert root.tag==NS+'swSolidWorks'
            D={x.get('id'):x.attrib for x in root.iter(NS+'swFile') if x.get('swDocType')=='PART'}
            M={x.get('id'):x.attrib for x in root.iter(NS+'swModel')}
            for x in root.iter(NS+'swConfiguration'):
                i=int(x.get('swID'));m=M[x.get('swModelRef')]
                if m.get('swConfigurationId')!=str(i): continue
                f=D[m['swFileRef']]
                keys.update(f.keys())
                assert i not in models
                models[i]=f
        except (KeyError,TypeError,AttributeError,ValueError,AssertionError,ET.ParseError,zlib.error):pass
    for i,n,v in rs:
        mm=re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I)
        if not mm:continue
        cfg=int(mm[1]);b=base64.b64decode(v,validate=True)
        X=W.pop((h,i),[])
        if mode=='original' and not X:continue
        z=b.find(V,18)
        valid=len(b)>=22 and b.startswith(PART) and (q:=18+U32(b,14))<=len(b)-4 and q+4+U32(b,q)==len(b)
        if mode=='net' and valid and z-18 in widths:X.append((c,18,z,len(b)))
        for cc,a,z,l in X:
            assert cc==c and l==len(b) and a==18 and valid and b.startswith(V,z)
            row=Counter(); f=None
            x=cfgroot(b,a,z)
            if x is not None:
                p,nm=x
                row['checkedNodeName']+=1
                version=U32(b,a+4)
                row['releaseAtPlus4']+=version==c
                row['releaseMatchesAnyHistory']+=version in history
                row['releaseMatchesFirstHistory']+=bool(history and version==history[0])
                row['releaseMatchesLastHistory']+=bool(history and version==history[-1])
                row['releaseMatchesDistinctPriorHistory']+=version!=c and version in history
                row['releaseLiteralZero']+=not version
                row['releaseOutsideHistorySmallCode']+=0<version<=25000 and version not in history
                row['releaseOver25000']+=version>25000
                row['historyShiftedReleaseMatches']+=sum(U32(b,a+4+j) in history for j in shift)
                row['releaseAtPlus4Shifted']+=sum(U32(b,a+4+j)==c for j in shift)
                row['shiftedRoot']+=sum(cfgroot(b,a+j,z)is not None for j in shift)
                row['ownHeaderScope']+=cfg in hw
                row['ownManagerScope']+=cfg in cm
                row['sameOwnHeaderNameOrAlias']+=nm in hw.get(cfg,())
                row['sameOwnManagerName']+=nm==cm.get(cfg)
                row['wrongHeaderNameOrAlias']+=sum(nm in names for k,names in hw.items()if k!=cfg)
                row['wrongManagerName']+=sum(nm==t for k,t in cm.items()if k!=cfg)
                row['ownFeaturesPartFile']+=cfg in models
                f=[a+8,a+26,p]
                names=[models[cfg].get(k)for k in ('swFileName','swName','swFilePath','swPath','swTitle')] if cfg in models else []
                def stem(q):return re.sub(r'\.sldprt$','',re.split(r'[/\\]',q)[-1],flags=re.I) if q else ''
                row['ownFeaturesFileStem']+=any(nm==stem(t) for t in names)
                row['ownFeaturesCasefoldStem']+=any(nm.casefold()==stem(t).casefold() for t in names)
                row['ownFeaturesStemWithExtension']+=any(nm==re.split(r'[/\\]',t)[-1] for t in names if t)
                row['wrongFeaturesFileStem']+=sum(any(nm==stem(f.get(k))for k in ('swFileName','swName','swFilePath','swPath','swTitle'))
                                                 for j,f in models.items()if j!=cfg)
            R.append([h,i,c,a,z,l,cfg,dict(row),f]);C.update(row);parts.add(h);codes.add(c)
assert not W and (mode=='original' or seen==net)
print(json.dumps(dict(counts=C,windows=len(R),parts=len(parts),saveCodes=len(codes),
    featurePartFieldPresence=keys,rows=sorted(R)),sort_keys=True,separators=(',',':')))
