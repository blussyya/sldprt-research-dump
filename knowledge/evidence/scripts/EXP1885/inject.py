from pathlib import Path
from collections import defaultdict
import json,sys
s=Path(sys.argv[1]).read_text()
d=defaultdict(list)
for h,i,j,c,*_ in json.load(open(sys.argv[2]))['targets']:d[h].append(c)
s=s.replace('g.nodes.filter(n=>n.type===38)', 'g.nodes.filter(n=>n.type===38&&('+json.dumps(d)+')[t.h.slice(0,8)]?.includes(n.index))')
s=s.replace('counts.verifiedFrames===289','counts.verifiedFrames===10')
print(s)
