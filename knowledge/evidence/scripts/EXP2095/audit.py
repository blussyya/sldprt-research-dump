"""Recount three disjoint offset spaces through EXP2093."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1]); refs={}
def raw(exp,name):
    p=S/f'EXP{exp}'; b=(p/name).read_bytes(); digest=sha256(b).hexdigest()
    if (p/'SHA256SUMS').exists():
        m={n:h for h,n in (v.split(maxsplit=1) for v in (p/'SHA256SUMS').read_text().splitlines())}
        assert m[name]==digest,(exp,name)
    refs[f'EXP{exp}/{name}']=digest
    return lzma.decompress(b) if name.endswith('.xz') else b

base=json.loads(raw(2044,'counts.json'))
lb=json.loads(raw(2029,'counts.json'))
residual=[]
for line in raw(2029,'residual.ndjson.xz').splitlines():residual.append(json.loads(line))
L={(h,i,j):xs for h,i,j,xs in residual}
assert len(L)==lb['frames']==289
B=Counter({k:int(v) for k,v in lb['byField'].items()})
assert B==Counter({'ATTRIB_DEF.next|p':5936,'BODY.next|p':568,'BODY.previous|p':544,'INTERSECTION_DATA.values|f':70928})
summed=Counter()
for xs in L.values():
    for a,z,field,kind in xs:summed[field+'|'+kind]+=z-a
assert summed==B and sum(B.values())==lb['remaining']
I=json.loads(raw(186,'atlas.json.xz'))
assert isinstance(I,dict)
types={(h[:8],i):t for h,meta in I.items() for i,(t,sz,rs) in enumerate(meta[4])}
add=Counter(); sub=Counter(); drows=[]; extracted=defaultdict(list); optional=defaultdict(list)
for n in range(2045,2094):
    fs=[k for k in ('delta.json','delta.json.xz') if (S/f'EXP{n}'/k).is_file()]
    if not fs:continue
    r0=json.loads(raw(n,fs[0]))
    for k in fs[1:]:assert json.loads(raw(n,k))==r0
    dstat=Counter()
    for h,i,j,*pp in r0:
        patch,=pp
        for a,z,name,code,old in patch:
            assert code==n and 0<=a<z
            if j is None:
                assert old=='outside'
                h0=h[:8]; t=types[h0,i]
                for u,v in extracted[h0,i]:assert v<=a or z<=u
                extracted[h0,i].append((a,z))
                add[t]+=z-a; dstat[t]+=z-a
            else:
                assert old=='plain'
                matches=[(field,kind) for u,v,field,kind in L[h,i,j] if u<=a<z<=v]
                (field,kind),=matches
                for u,v in optional[h,i,j]:assert v<=a or z<=u
                optional[h,i,j].append((a,z))
                sub[field+'|'+kind]+=z-a;dstat['optionalNative']+=z-a
    drows.append([n,dict(dstat)])
assert [q[0] for q in drows]==[2051,2057,2068,2075,2076,2077,2083,2084,2093]
assert set(add)=={'Config-N-ResolvedFeatures','CMgr','Config-N'}
assert sum(add.values())==1714 and add['Config-N-ResolvedFeatures']==510 and add['Config-N']==300
assert sub=={'INTERSECTION_DATA.values|f':112}
left=dict(extracted=base['remainingBytes']['extracted']-sum(add.values()),
          resolvedFeatures=base['remainingResolvedFeatures']-add['Config-N-ResolvedFeatures'],
          ordinaryConfig=base['remainingConfigN']-add['Config-N'],
          staticExpanded=base['remainingBytes']['expanded'],
          optionalLocalBodies=sum(B.values())-sum(sub.values()),
          optionalIntersectionData=B['INTERSECTION_DATA.values|f']-sub['INTERSECTION_DATA.values|f'])
assert left=={'extracted':6655222,'resolvedFeatures':3694564,'ordinaryConfig':813584,'staticExpanded':683,
              'optionalLocalBodies':77864,'optionalIntersectionData':70816}
print(json.dumps({'through':2093,'offsetNamespaces':left,'patches':drows,'inputs':refs},
                 sort_keys=True,separators=(',',':')))
