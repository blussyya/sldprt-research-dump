from collections import defaultdict
from pathlib import Path
import json,lzma,sys
s,root=map(Path,sys.argv[1:])
net={x.stem for x in root.glob('*.sldprt')}
with lzma.open(s/'EXP1448/checked.json.xz','rt') as f:
    checked={x['h'][:8]:(x['h'],x['code']) for x in json.load(f)['rows'] if x['h'] in net and x['group']=='net'}
by=defaultdict(lambda:defaultdict(list))
with lzma.open(s/'EXP1160/net-copied-native-words.json.xz','rt') as f:
    for prefix,i,a,*_ in json.load(f):
        if prefix not in checked:continue
        h,c=checked[prefix]
        by[c][h].append((h,c,i,a,None,None))
rows=sorted({row for c,d in by.items() for h in sorted(d,key=lambda h:(-len(d[h]),h))[:2] for row in d[h]})
assert rows
print(json.dumps(dict(rows=rows),separators=(',',':')))
