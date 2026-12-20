"""Emit only uniquely supported rounded two-word observations."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys

q,p,z=map(Path,sys.argv[1:4])
proof = json.loads(q.read_bytes())
original = json.loads(lzma.decompress(p.read_bytes()))
frames={(f['h'],f['stream'],f['frame']):f for f in original['frames']}
charts={(f['h'],f['stream'],f['frame'],r['curve']):r for f in
        json.loads(lzma.decompress(z.read_bytes()))['frames'] for r in f['records']}
out=defaultdict(list)
for h,i,j,c,chart,data,surface,slot,row,a,b,kind,ties,valid,s,d in proof['rows']:
    p=frames[h,i,j]
    rec=charts[h,i,j,c]
    assert kind=='rounded' and not ties and valid>0
    assert (p['streamDigest'],p['expandedDigest'])==(s,d)
    assert rec['chart']==chart and rec['data']==data and rec['uvType']==4
    assert rec['surfaceOrder'][slot]==[surface,'B_SURFACE']
    assert 0<=row<rec['sampleCount']
    assert a==rec['dataRange'][0]+32*row+16*slot and b==a+16<=rec['dataRange'][1]
    out[h[:8],i,j].append([a,b,'intersectionData.orderedBSurfacePairRoundsToSavedXYZ',1745,'plain'])
assert len(out)==2 and sum(map(len,out.values()))==39
rows=[[*k,sorted(v)] for k,v in sorted(out.items())]
assert all(all(x[1]<=y[0] for x,y in zip(v,v[1:])) for *_,v in rows)
print(json.dumps(rows,separators=(',',':')))
