from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs
W=defaultdict(list)
for r in json.load(open(sys.argv[3]))['rows']:
    if r[2] in (9000,11000):
        W[r[0],r[1]].append(r)
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if not any(k[0]==d for k in W):continue
    for s in f['streams']:
        i=s['id']
        b=s['data']
        for r in W[d,i]:
            off=r[3]-12
            tag,slot,owner,stamp=struct.unpack_from('<HHII',b,off)
            assert slot==r[17] and owner==r[7] and stamp==r[8]
            out.append([d,i,r[2],off,tag,slot,owner])
print(json.dumps(sorted(out),separators=(',',':')))
