"""Find the specialized SWIFT classes in the independent schema set."""
import base64
from collections import Counter
import json
import re
import struct
import sys

exclude=set(json.load(open(sys.argv[1])))
classes=['moSwiftPlane_c','moSwiftFPlaneRef_c','moSwiftPlaneGeom_c','moFaceRef_c','moFromSktEntSurfIdRep_c']
patterns=[struct.pack('<3H',65535,1,len(k))+k.encode() for k in classes]
seen=Counter();rows=[]
for line in sys.stdin:
    h,c,streams=json.loads(line)
    if h in exclude:continue
    for i,n,v in streams:
        m=re.fullmatch(r'SWIFT/Config-?(\d+)-Schema(\d+)',n,re.I)
        if not m:continue
        b=base64.b64decode(v);seen['schemas']+=1
        hit=[[j,[u.start() for u in re.finditer(re.escape(p),b)]] for j,p in enumerate(patterns)]
        for j,q in hit:seen[classes[j]]+=len(q)
        rows.append([h,i,c,int(m[1]),int(m[2]),hit])
print(json.dumps(dict(counts=seen,rows=sorted(rows)),sort_keys=True,separators=(',',':')))

