from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,sys
S=Path(sys.argv[1]).resolve();p=S/'EXP1702/coverage.py';q=spec_from_file_location('fixed_atlas',p)
m=module_from_spec(q);q.loader.exec_module(m)
assert Path(m.__file__).resolve()==p
files=m.read(186,'atlas')
meta={(h[:8],i):(h,c,x[1]) for h,(c,_,_,_,ss) in files.items() for i,x in enumerate(ss) if x[0]=='CMgr'}
A={(h,i):rr for h,i,rr in m.read(186,'ledger') if (h,i) in meta}
for e in m.ATLAS_DELTAS:
    for h,i,j,rr in m.checked(e,'delta'):
        if j is None and (h,i) in A:A[h,i]=m.merge(A[h,i],rr,meta[h,i][2])
out=[]
for k,rr in A.items():
    h,c,L=meta[k]
    for i,(a,z,role,*_) in enumerate(rr):
        if role=='outside':
            out.append([h,k[1],c,a,z,rr[i-1][2] if i else '<start>',rr[i+1][2] if i+1<len(rr) else '<end>',L])
print(json.dumps(sorted(out),separators=(',',':')))
