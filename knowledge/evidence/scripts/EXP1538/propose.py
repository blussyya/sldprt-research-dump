"""Keep the existing History labels inside the appearance-end copies."""
from collections import defaultdict
import json
from pathlib import Path
import sys

p=json.load(Path(sys.argv[1]).open())
d=defaultdict(list)
for h,n,a,b,k in json.load(Path(sys.argv[2]).open()):
    d[h,n].append((a,b))
r=[]
for kind,h,n,code,a,manager,at,length,clock,shifted,sibling in p['rows']:
    if kind!='original':continue
    assert length>=25 and clock==a+93
    z=a+(93 if length>=93 else 25)
    fixed=[(a,a+20,'swiftSchema.appearanceEndMarkerCopy')]
    if length>=93:fixed.append((a+43,a+47,'swiftSchema.appearanceEndEmptyCStringCopy'))
    existing=sorted([*fixed,*[(x,y,None)for x,y in d[h,n] if a<=x<z]])
    cursor=a
    for x,y,k in existing+[(z,z,None)]:
        assert cursor<=x<=y<=z
        if cursor<x:r.append([h,n,cursor,x,'swiftSchema.appearanceEndCopyUnknown'])
        if k:r.append([h,n,x,y,k])
        cursor=y
assert sum(z-a for h,n,a,z,k in r)==885
print(json.dumps(sorted(r),separators=(',',':')))
