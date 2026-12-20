from pathlib import Path
import json
import lzma
import sys

p=Path(sys.argv[1])
with (lzma.open if p.suffix=='.xz' else open)(p,'rt') as f:
    proof=json.load(f)
audit=json.load(open(sys.argv[2]))
assert set(audit['checkedScopes'])=={'static','geometry','topology','syntax','attributes'}
assert all(r['overlapBytes']==0 for r in audit['checkedScopes'].values())
out=[]
for f in proof['frames']:
    spans=f['candidateSpans']
    assert all(0<=a<z<=f['bytes'] for a,z,_ in spans)
    assert all(spans[i-1][1]<=row[0] for i,row in enumerate(spans) if i)
    out.append([f['h'][:8],f['stream'],f['frame'],[[a,z,role,1689,'plain'] for a,z,role in spans]])
assert sum(len(x[3]) for x in out)==2404
assert sum(z-a for f in out for a,z,*_ in f[3])==32064
print(json.dumps(out,separators=(',',':')))
