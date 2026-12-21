import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1])
def load(e,f):return json.load(lzma.open(p/f'EXP{e}'/f))
keys=[];rows=[];ids=set()
for h,i,j,d,rs in load(2101,'proof.json.xz')['scope']:
    r=[x for x in rs if x[2:4]==[4,['PLANE','CONE']]]
    if r:
        rows.append([h,i,j,d,r]);ids.add((h,i,j))
        keys.extend((h,i,j,x[4],x[1]-x[0]) for x in r)
assert len({x[:4] for x in keys})==42 and sum(x[-1] for x in keys)==4872
s=[x for x in load(1670,'scope.json.xz') if (x['h'],x['stream'],x['frame']) in ids]
assert len(s)==len(ids)
print(json.dumps(dict(wanted=rows,scope=s)))
