import lzma
from hashlib import sha256
import json,sys
from pathlib import Path
from collections import defaultdict
import importlib.util
p=Path(sys.argv[1]).resolve()
f=p/'EXP1702/coverage.py';spec=importlib.util.spec_from_file_location('atlas',f)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert Path(m.__file__).resolve()==f
head=(p/'EXP2112/rank.py').read_text()
exec(head[head.index('later=('):head.index('for serial')])
later=(*later,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)
A={(h[:8],i):(h,c,n)for h,(c,_,_,_,rr)in m.read(186,'atlas').items()for i,(role,n,_) in enumerate(rr)if role=='Config-N'}
Q=json.load(open(sys.argv[2])); wanted={(r['h'][:8],r['i']) for r in Q}; A={k:v for k,v in A.items()if k in wanted}
B={(h,i):rr for h,i,rr in m.read(186,'ledger')if (h,i) in A}
for k in (*m.ATLAS_DELTAS,*later):
 for h,i,j,rr in new_delta(k):
  if j is None and (h,i) in B:B[h,i]=m.merge(B[h,i],rr,A[h,i][2])

patches={}
for exp in (2186,2194):
 for h,i,a,z,*_ in json.load(open(p/f'EXP{exp}/proposal.json')):
  patches.setdefault((h[:8],i),[]).append((a,z,exp))
out=[]
for r in Q:
 h,i,z=r['h'],r['i'],r['z']; key=h[:8],i
 a,q=z+12,z+24
 source=[[max(a,x),min(q,y),t] for x,y,t,*_ in B[key] if x<q and y>a]
 assert sum(y-x for x,y,_ in source)==12
 overlays=[[max(a,x),min(q,y),e]for x,y,e in patches.get(key,[])if x<q and y>a]
 eligible=bool(r['primary'] or r['rollback'] or r['laterBase']) and not r['shifted']
 if eligible and source==[[a,q,'outside']] and not overlays:
  label='configLiteralNaming.ownedNativeTripleLE32'
  out.append([h,i,a,q,label,'outside',r['cls'],r['partId']])
 print(json.dumps([h,i,a,q,source,overlays,eligible]),file=sys.stderr)
print(json.dumps(sorted(out),separators=(',',':')))
