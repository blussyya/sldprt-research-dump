"""Summarize the repeated tolerance check without storing raw mass-property values."""
import hashlib,gzip,json,sys
from pathlib import Path

files,out=map(Path,sys.argv[1:3])
rows=sorted(r for f in sorted(files.glob('*.jsonl')) for r in map(json.loads,f.open()))
assert len(rows)==len({r[0] for r in rows})==974 and all(len(r)==6 for r in rows)
res={}
for name,bbox,rel in [('tighter',1e-5,1e-8),('looser',1e-3,1e-4)]:
    check=lambda e:set(q[0] for q in rows if q[1]<=bbox and max(e(q))<=rel)
    base=check(lambda r:r[2:4])
    adapt1=check(lambda r:r[4][0][:2])
    adapt2=check(lambda r:r[4][1][:2])
    res[name]=dict(default=len(base),eps1e8=len(adapt1),eps1e10=len(adapt2),
                   recovered=sorted(adapt2-base),lost=sorted(base-adapt2),
                   bothAdaptive=len(adapt1&adapt2),allThree=len(adapt1&adapt2&base))
stable=[r for r in rows if max(max(q) for q in r[5])>1e-7]
def norm(f):
    return float(f"{f:.9g}")

compact=[[r[0],*map(norm,r[1:4]),*[list(map(norm,q[:2])) for q in r[4]],
          *[list(map(norm,q)) for q in r[5]]] for r in rows]
payload=json.dumps(compact,separators=(',',':')).encode()
out.write_bytes(gzip.compress(payload,mtime=0))
print(json.dumps(dict(rowsSHA256=hashlib.sha256(payload).hexdigest(),eligible=len(rows),
                      changedByMoreThan1eMinus7=[r[0] for r in stable],bars=res),
                 sort_keys=True,indent=2))
