"""Write the checked outside scalar words and no framing fields."""
from collections import defaultdict
import json
import lzma
import sys

with lzma.open(sys.argv[1]) as p:
    proposals=json.load(p)['proposed']
assert len(proposals)==221
W=defaultdict(list)
for h,i,a,z,k in proposals:
    assert z==a+8 and k=='componentTail.checkedCreatedFaceRadiusMetresLE64'
    W[h,i].append([a,z,k,1657,'outside'])
for rows in W.values():
    rows.sort()
    assert all(r[1]<=s[0] for r,s in zip(rows,rows[1:]))
print(json.dumps([[h,i,None,rows] for (h,i),rows in sorted(W.items())],separators=(',',':')))
