from hashlib import sha256
import json
from pathlib import Path
import sys

p,q,r,u=map(Path,sys.argv[1:])
candidate=json.loads(p.read_bytes())
short={(h[:8],i,j):rs for h,i,j,rs in candidate}
matched=0
for exp,path in [(1771,r),(1774,u)]:
    data=path.read_bytes()
    root=q/f'EXP{exp}'
    expected=(root/'delta.sha256').read_text().strip() if exp==1774 else next(d for d,f in
        (line.split() for line in (root/'SHA256SUMS').read_text().splitlines()) if f=='delta.json')
    assert sha256(data).hexdigest()==expected
    for h,i,j,spans in json.loads(data):
        rows=short.get((h[:8],i,j),[])
        assert all(z<=a or b<=x for x,z,*_ in spans for a,b,*_ in rows)
        matched+=len(spans)
print(json.dumps({'additionalDisjointIntervals':matched},separators=(',',':')))
