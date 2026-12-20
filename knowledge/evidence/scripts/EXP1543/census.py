"""List outside ranges using atlas metadata, without opening stream bodies."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as atlas

ranges={}
scope={}
for h,(code,_,_,_,streams) in atlas.read(186,'atlas').items():
    for i,(kind,_,parts) in enumerate(streams):
        for j,p in enumerate(parts):
            key=h[:8],i,j
            ranges[key]=p[-1]
            scope[key]=(h,code,i,j,kind,*p[:5])

for e in atlas.ATLAS_DELTAS:
    for d,i,j,patch in atlas.checked(e,'delta'):
        if j is not None:
            key=d,i,j
            ranges[key]=atlas.merge(ranges[key],patch,scope[key][-1])

counts=Counter()
items=[]
for key,rs in sorted(ranges.items()):
    gaps=[]
    for n,(a,z,label,*_) in enumerate(rs):
        if label!='outside':
            continue
        counts[scope[key][4]]+=z-a
        gaps.append([a,z,rs[n-1][2] if n else None,rs[n+1][2] if n+1<len(rs) else None])
    if gaps:items.append([*scope[key],gaps])

print(json.dumps(dict(byFamily=counts,items=items),sort_keys=True,separators=(',',':')))
