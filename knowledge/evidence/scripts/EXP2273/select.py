from hashlib import sha256
from pathlib import Path
import json,sys

p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='ae5f644728787aa6fc3d9c58548f2129f4b0fb190122f749302566ee4b8935ca'
out=[]
for f in json.loads(p):
    if f['code'] not in (8000,15000,16000):continue
    axes=[(r['surface'],r['directFace'],r['axis']) for r in f.get('rows',[])
          if r['state']=='strict nonperiodic sentinel tail' and r['directFace'] is not None]
    ids=sorted({a[0] for a in axes})[:2]
    if not ids:continue
    out.append(dict(h=f['h'],code=f['code'],config=f['config'],digest=f['digest'],streamDigest=f['streamDigest'],
                    sample=[a for a in axes if a[0] in ids]))
assert len(out)==4 and sum(len({a[0] for a in f['sample']}) for f in out)==8
print(json.dumps(dict(rows=out),separators=(',',':')))
