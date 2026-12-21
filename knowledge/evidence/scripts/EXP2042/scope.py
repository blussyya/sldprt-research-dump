"""Pin independent Net region starts without opening any model payloads."""
from pathlib import Path
import json
import lzma
import sys

s=Path(sys.argv[1])
ids={q['h'][:8]:q['h'] for q in json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows'] if q['group']=='net'}
a=json.load(lzma.open(s/'EXP499/sldprt-net.json.xz'))['tables']
rows=[(ids[h],i,c,max(0,a-320),a,'heldout','sketchRegion.outerListTag',None) for h,i,c,a,z,*_ in a if h in ids]
print(json.dumps(dict(rows=sorted(rows),refusedNoFullPinnedFile=len(a)-len(rows)),sort_keys=True,separators=(',',':')))
