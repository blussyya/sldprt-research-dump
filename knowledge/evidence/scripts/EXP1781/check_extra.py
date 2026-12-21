from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

p,r,u,v=map(Path,sys.argv[1:])
proposed={(h[:8],i,j):rows for h,i,j,rows in json.loads(p.read_bytes())}
counts={}
for n,x in [(1776,u),(1778,v)]:
    b=x.read_bytes()
    path=r/f'EXP{n}'
    if (path/'delta.sha256').exists():
        expected=(path/'delta.sha256').read_text().strip()
    else:
        expected,=[d for d,nm in (a.split() for a in (path/'SHA256SUMS').read_text().splitlines()) if nm=='delta.json']
    assert sha256(b).hexdigest()==expected
    c=0
    for h,i,j,rows in json.loads(b):
        aa=proposed.get((h[:8],i,j),[])
        assert all(z<=a or b<=x for x,z,*_ in rows for a,b,*_ in aa)
        c+=len(rows)
    counts[n]=c
print(json.dumps(counts,sort_keys=True,separators=(',',':')))
