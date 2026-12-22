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
B={(h,i):rr for h,i,rr in m.read(186,'ledger')if (h,i) in A}
for k in (*m.ATLAS_DELTAS,*later):
 for h,i,j,rr in new_delta(k):
  if j is None and (h,i) in B:B[h,i]=m.merge(B[h,i],rr,A[h,i][2])
out=[]
for key,rr in B.items():
 h,c,n=A[key]
 for j,(a,z,k,*_)in enumerate(rr[1:-1],1):
  if k=='outside' and rr[j-1][2]=='crossArchiveNaming.storedSecond'and rr[j+1][2]=='crossArchiveNaming.featureClassTag':
   out.append([h,key[1],c,a,z,'crossArchiveNaming.storedSecond','crossArchiveNaming.featureClassTag',n,'Config-N'])
print(json.dumps(dict(rows=sorted(out)),separators=(',',':')))
