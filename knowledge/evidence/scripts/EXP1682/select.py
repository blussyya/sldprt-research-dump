"""Select the remaining VisualStates ranges from the pinned expanded atlas."""
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import sys

base=Path(sys.argv[1]).absolute()
spec=spec_from_file_location('selected_coverage',base/'coverage.py')
c=module_from_spec(spec)
spec.loader.exec_module(c)
assert Path(c.__file__).absolute()==base/'coverage.py'
assert c.ATLAS_DELTAS[-1]==1675
targets={}
for sha,(code,_,_,physical,streams) in c.read(186,'atlas').items():
    for i,(kind,total,parts) in enumerate(streams):
        if kind!='VisualStates__ZLB':continue
        for j,pt in enumerate(parts):
            assert len(pt)>=6
            targets[sha[:8],i,j]=[sha,code,total,pt[4],pt[:-1],pt[-1]]
for no in c.ATLAS_DELTAS:
    for h,i,j,rows in c.checked(no,'delta'):
        key=h,i,j
        if key not in targets:continue
        q=targets[key]
        q[-1]=c.merge(q[-1],rows,q[3])
out=[]
for (h,i,j),(sha,c,total,size,info,ranges) in sorted(targets.items()):
    gaps=[]
    for k,(a,z,label,*_) in enumerate(ranges):
        if label=='outside':
            gaps.append([a,z,ranges[k-1][2] if k else None,ranges[k+1][2] if k+1<len(ranges) else None])
    if gaps:out.append(dict(h=sha,i=i,j=j,c=c,total=total,size=size,info=info,gaps=gaps,ranges=ranges))
assert sum(z-a for q in out for a,z,*_ in q['gaps'])==427
print(json.dumps(out,sort_keys=True,separators=(',',':')))
