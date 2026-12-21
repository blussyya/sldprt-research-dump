from pathlib import Path
from collections import defaultdict
import json,sys
s=Path(sys.argv[1]).read_text()
d=defaultdict(set);scope=set()
for h,i,j,c,*_ in json.load(open(sys.argv[2]))['targets']:
    d[h].add(c);scope.add((h,i,j))
s=s.replace('g.nodes.filter(n=>n.type===38)', 'g.nodes.filter(n=>n.type===38&&('+json.dumps({h:sorted(v) for h,v in d.items()})+')[t.h.slice(0,8)]?.includes(n.index))')
s=s.replace('counts.verifiedFrames===289',f'counts.verifiedFrames==={len(scope)}')
print(s)
