"""Bind exact chart sample angle ranges to the checked native frame."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys

assert len(sys.argv)==3
frames={(r['h'],r['stream'],r['frame']):r for r in json.loads(lzma.decompress(Path(sys.argv[2]).read_bytes()))['frames']}
out=defaultdict(list)
for h,i,j,curve,surface,data,slot,row,kind,sense,turn,a,ns,d1,d2 in json.loads(Path(sys.argv[1]).read_text())['rows']:
    f=frames[h,i,j]
    assert (f['streamDigest'],f['expandedDigest'])==(d1,d2)
    assert kind in ('CYLINDER','CONE') and sense==1 and turn in (0,1) and slot in (0,1) and 0<=a<a+8<=f['bytes']
    out[h[:8],i,j].append([a,a+8,'intersectionData.roundedLiteral'+kind.title()+'SampleAngleRadiansBE64',1715,'plain'])
assert len(out)==7 and sum(map(len,out.values()))==334
rows=[[*k,sorted(v)] for k,v in sorted(out.items())]
assert all(all(j[1]<=n[0]for j,n in zip(v,v[1:])) for *_,v in rows)
print(json.dumps(rows,separators=(',',':')))
