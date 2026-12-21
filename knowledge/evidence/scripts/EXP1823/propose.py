import json,lzma,sys
from pathlib import Path
proof,p=map(Path,sys.argv[1:])
r=json.loads(proof.read_text())
prior=json.load(lzma.open(p/'EXP1725/proof.json.xz'))
assert r['counts']['checked']==prior['counts']['auxParent.SPUN_SURF.profile']==342
rows=[]
for h,i,j,d,code,signals in r['frames']:
    spans=sorted([a,b,'localSpunSurface.typedProfilePointer',1823,'plain'] for _,a,b,*_ in signals)
    assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
    rows.append([h,i,j,d,spans])
assert sum(z-a for x in rows for a,z,*_ in x[-1])==872
print(json.dumps(rows,separators=(',',':')))
