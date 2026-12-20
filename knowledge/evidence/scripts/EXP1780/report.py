"""Retain only the B_CURVE heads and verify the EXP1691 frame replay."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

root,raw,dest=map(Path,sys.argv[1:])
report=json.loads(raw.read_bytes())
previous=json.loads(lzma.decompress((root/'EXP1691/proof.json.xz').read_bytes()))
base=report['frames']
assert len(base)==289
counts=Counter()
controls=Counter()
delta=[]
scope=[]
for p in sorted(base,key=lambda f:(f['h'],f['stream'],f['frame'])):
    rows=p.pop('bcRoles')
    c=p.pop('bcCounts')
    c0=p.pop('bcControls')
    counts.update(c)
    controls.update(c0)
    assert all(0<=a<z<=p['bytes'] and z-a in (2,4) and role.startswith('localB_CURVE.') for a,z,role in rows)
    if rows:
        delta.append([p['h'][:8],p['stream'],p['frame'],[[*x,1780,'plain'] for x in rows]])
        scope.append([p['h'],p['stream'],p['frame'],p['code'],p['expandedDigest'],len(rows),sum(z-a for a,z,*_ in rows)])
assert report==previous
assert counts['records']==4037
assigned=sum(len(v) for *_,v in delta)
bytes_read=sum(z-a for *_,v in delta for a,z,*_ in v)
blob=(json.dumps(delta,separators=(',',':'))+'\n').encode()
dest.write_bytes(blob)
print(json.dumps(dict(frames=scope,counts=counts,controls=controls,rangeCount=assigned,rangeBytes=bytes_read,
                      deltaSHA256=sha256(blob).hexdigest()),sort_keys=True,separators=(',',':')))
