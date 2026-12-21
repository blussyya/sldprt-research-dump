from collections import defaultdict
import json,lzma,sys
from pathlib import Path
s,r=map(Path,sys.argv[1:])
B=defaultdict(list)
with lzma.open(s/'EXP1448/checked.json.xz','rt') as f:
    for q in json.load(f)['rows']:
        h=q['h'];c=q['code']
        if q['group']=='net' and c in (11000,12000,13000,15000) and (r/(h+'.sldprt')).is_file():B[c].append(h)
rows=[(h,c,-1,0,0) for c,hs in sorted(B.items()) for h in sorted(hs)]
assert rows
print(json.dumps(dict(rows=rows),separators=(',',':')))
