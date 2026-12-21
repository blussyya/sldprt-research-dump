from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])
source=json.loads(lzma.open(p/'EXP2123/rows.json.xz').read())
out=[]
for r in source:
    x=[(z['curve'],z['routes']['route']['edge'],z['surfaceIDs'],z['order'])
       for z in r['rows'] if (z['routes']['route'] or {}).get('kind')=='wrapped'
       and (z['routes']['route'] or {}).get('status')=='boundSameSurfacePair']
    if x:out.append([r['h'],r['stream'],r['frame'],r['expandedDigest'],x])
assert len(out)==2 and sum(len(r[-1]) for r in out)==76
print(json.dumps(out,separators=(',',':')))
