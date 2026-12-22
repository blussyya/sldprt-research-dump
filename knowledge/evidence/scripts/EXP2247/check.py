"""Check whether scoped external-document records name the local numbered model."""
from base64 import b64decode
from collections import Counter,defaultdict
from pathlib import Path
import json,lzma,re,struct,sys,zlib
from xml.etree import ElementTree as ET

S, rank, mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import EXTERNAL,read
sys.path.insert(0,str(S/'EXP191'))
from manager import headers,manager
sys.path.insert(0,str(S/'EXP198'))
from appearance import V,U,prefix
src=S/'EXP2165/check.py'
t=src.read_text()
G=dict(GUID=bytes.fromhex('231dd571da8148a2a85898b21b89ef99'),ET=ET,zlib=zlib,struct=struct)
exec(compile(t[t.index('def xml('):t.index('def U32(')],str(src),'exec'),G)
NS='{http://www.solidworks.com/sw2003/schema}'
F=json.loads(rank.read_bytes())
K=('externalDocument.configurationString','appearance.declaration')
R=[r for r in F['rows'] if tuple(r[5:7])==K and r[-1]=='Config-N']
assert len(R)==76 and sum(r[4]-r[3] for r in R)==14606
wanted=defaultdict(set)
for h,i,c,a,z,l,r,n,k in R:wanted[h,i].add((c,a,z,n))
widths={r[4]-r[3] for r in R}
C=Counter();out=[]
expected={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
seen=set()
for h,code,rows,history in map(json.loads,sys.stdin):
    if mode=='net':assert h in expected
    assert h not in seen
    seen.add(h)
    data={n.split('/')[-1].lower():b64decode(v) for _,n,v in rows}
    H={};M={};P={}
    try:H={r[4]:r[6:8] for r in headers(data['cmgrhdr2'],code)[0]}
    except (KeyError,AssertionError,ValueError,struct.error,IndexError,UnicodeError):pass
    try:M={r[3]:r[4] for r in manager(data['cmgr'])}
    except (KeyError,AssertionError,ValueError,struct.error,IndexError,UnicodeError):pass
    fs=[(k,v) for k,v in data.items() if k in ('features','features__zlb')]
    if len(fs)==1:
        k,v=fs[0]
        try:
            root=G['xml'](v,k)
            assert root.tag==NS+'swSolidWorks'
            D={x.get('id'):x.attrib for x in root.iter(NS+'swFile') if x.get('swDocType')=='PART'}
            Q={x.get('id'):x.attrib for x in root.iter(NS+'swModel')}
            for x in root.iter(NS+'swConfiguration'):
                n=int(x.get('swID')); q=Q.get(x.get('swModelRef'),{})
                if q.get('swConfigurationId')==str(n) and q.get('swFileRef') in D:
                    assert n not in P
                    P[n]=D[q['swFileRef']]
        except (TypeError,KeyError,ValueError,AttributeError,AssertionError,ET.ParseError,zlib.error):
            P={}
    for i,n,v in rows:
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)',n,re.I)
        if not m:continue
        cfg=int(m[1]); b=b64decode(v)
        ws=wanted.pop((h,i),set()) if mode=='original' else set()
        if mode=='original' and not ws:continue
        ext=defaultdict(list)
        for m in re.finditer(re.escape(EXTERNAL),b):
            try:
                _,values,_,_,_,a,name=read(b,m.end(),code)
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
                continue
            ext[a].append((m.start(),values,name))
        candidates=[]
        for m in re.finditer(re.escape(V),b):
            z=m.start()
            try:
                q=b.index(U,m.end())
                prefix(b,m.end(),q)
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
                continue
            candidates.append(z)
        if mode=='net':
            ws={(code,a,z,len(b)) for a in ext for z in candidates if z-a in widths
                and not any(a<x<z for x in ext)}
        for cc,a,z,n0 in sorted(ws):
            assert cc==code and n0==len(b)
            C['windows']+=1
            if len(ext.get(a,[]))!=1 or z not in candidates:
                C['refusedIndependentFlanks']+=1
                continue
            start,values,name=ext[a][0]
            C['acceptedFlanks']+=1
            C['shiftTrials']+=8
            C['shiftedFlank']+=sum(a+k in ext for k in (-4,-2,2,4))+sum(z+k in candidates for k in (-4,-2,2,4))
            C['ownCMgrAndHeaderAgree']+=cfg in M and M[cfg] in H.get(cfg,())
            C['typedOwnFeaturesPart']+=cfg in P
            C['nonemptyExternalConfiguration']+=bool(name)
            own=bool(name) and name==M.get(cfg) and name in H.get(cfg,())
            sib=bool(name) and any(k!=cfg and name==t and name in H.get(k,()) for k,t in M.items())
            C['namedOwn']+=own
            C['namedSibling']+=sib
            paths=[P[cfg].get(k) for k in ('swFileName','swPath','swFilePath') if cfg in P]
            path=bool(len(values)==2 and re.search(r'[/\\]',values[0]))
            C['twoLiteralHandleStringsWithPath']+=path
            C['sameLiteralOwnPartPath']+=path and values[0] in paths
            C['sameNameAndSamePath']+=own and path and values[0] in paths
            # Compare only complete typed literal document records against the gap bytes.
            w=[b[q:x] for x,ys in ext.items() for q,_,_ in ys if (x<=a or q>=z) and q!=start]
            C['completeLeadingLiteralInGap']+=b[start:a] in b[a:z]
            C['completeLiteralPeerCandidates']+=len(w)
            C['completeLiteralPeerInGap']+=sum(x in b[a:z] for x in w)
            out.append([h,i,code,cfg,start,a,z,own,sib,path])
if mode=='original': assert not wanted
print(json.dumps(dict(mode=mode,counts=dict(C),rows=sorted(out)),sort_keys=True,separators=(',',':')))
