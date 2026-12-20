"""Map only the five body atom words with a checked same-body owner and name."""
from pathlib import Path
import json
import sys

proof,scope=map(Path,sys.argv[1:])
check={(h,i,c,a,z)for row in json.loads(scope.read_text()) for h,i,c,a,z in row['rows']}
rows=[]
for raw in json.loads(proof.read_text()):
    if len(raw.get('exact',()))!=1:continue
    r=raw['q']
    h,i,c,a,z=(r[k] for k in ('file','index','code','start','end'))
    assert (h,i,c,a,z) in check and not any(r['shifts'])
    assert len(r['offsets'])==5 and all(a<=x<x+4<=z for x in r['offsets'])
    rows.append([h,i,c,[[x,x+4,'filletBodyList.repeatedBodyAtom']for x in r['offsets']]])
print(json.dumps(rows,separators=(',',':')))
