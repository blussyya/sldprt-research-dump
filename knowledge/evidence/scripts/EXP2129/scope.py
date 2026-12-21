from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])
source=json.loads(lzma.open(p/'EXP2123/rows.json.xz').read())
out=[]
for r in source:
    x=[(z['curve'],z['routes']['route']['edge'],z['surfaceIDs'],z['order'])
       for z in r['rows'] if r['h'].startswith('3c4752f1') and r['frame']==0 and z['curve'] in {1124,1155,1218,3182}
       and (z['routes']['route'] or {}).get('status')=='boundSameSurfacePair']
    if x:out.append([r['h'],r['stream'],r['frame'],r['expandedDigest'],x])
assert len(out)==1 and sum(len(r[-1]) for r in out)==4
print(json.dumps(out,separators=(',',':')))
