"""Emit the four exact cylinder projection slots validated against the frame proof."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys

assert len(sys.argv)==3
frames={(r['h'],r['stream'],r['frame']):r for r in json.loads(lzma.decompress(Path(sys.argv[2]).read_bytes()))['frames']}
out=defaultdict(list)
for d,i,j,curve,data,chart,limit,row,slot,kind,role,spans,raw,source,expanded,same in json.loads(Path(sys.argv[1]).read_text())['rows']:
    f=frames[d,i,j]
    assert f['streamDigest']==source and f['expandedDigest']==expanded
    assert kind=='CYLINDER' and role=='rawAxisProjection' and same
    assert slot==1 and set(raw)=={'pvec','axis','x_axis'} and limit is None
    assert all(z-a==8 and 0<=a<z<=f['bytes']for a,z in spans)
    for a,z in spans:
        out[d[:8],i,j].append([a,z,'intersectionData.exactLiteralCylinderAxisProjection',1709,'plain'])
assert len(out)==1 and len({tuple(x)for x in next(iter(out.values()))})==4
print(json.dumps([[*k,sorted(v)] for k,v in sorted(out.items())],separators=(',',':')))
