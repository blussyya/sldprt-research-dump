"""Select the fixed code-four ordered cylinder cohort without fixture values."""
from pathlib import Path
from hashlib import sha256
import json,sys

p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='e38769324ab9a090b1c6d9c1d26135f91c3dfdff64d7a609412301b810e4fa2a'
out=[]
for f in json.loads(p):
    picked=[r for r in f.get('remaining',[]) if r.get('uv')==4 and r.get('family')==['CYLINDER','CYLINDER']]
    if picked:
        k={x:f[x]for x in ('h','code','config','stream','frame','streamDigest','expandedDigest')}
        out.append(dict(**k,rows=picked))
assert len(out)==3 and len({r['h']for r in out})==2
assert sum(len({q['curve']for q in r['rows']})for r in out)==25
assert sum(len(r['rows'])for r in out)==45
assert sum(q['end']-q['begin']for r in out for q in r['rows'])==5968
print(json.dumps(out,sort_keys=True,separators=(',',':')))
