"""Verify earlier native incidence and retain only new bound comparisons."""
from collections import Counter
from pathlib import Path
import json,lzma,sys
old=json.load(lzma.open(sys.argv[1]))
r=json.load(sys.stdin)
bounds=r.pop('bounds'); resolution=r.pop('bodyWord')
selected=[]
for row in r['offUses']:
    flags=row.pop('limits')
    if any(v=='strictlyAbove' for v in flags.values()):
        selected.append([row['edge'],row['face'],row['vertex'],row['kind'],flags])
assert r==old
print(json.dumps(dict(h=r['h'],frameDigest=r['digest'],body=r['body'],bodyResolutionWordBE=resolution,
                      offUses=len(r['offUses']),bounds=bounds,selectedAbove=selected),
                 sort_keys=True,separators=(',',':')))
