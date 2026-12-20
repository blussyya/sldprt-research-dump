"""Check all ten tested offsets against the existing EXP-1655 atom labels."""
from pathlib import Path
import json
import sys

root, fast, source = map(Path, sys.argv[1:])
sys.argv[1] = str(root.absolute())
sys.path[:0] = [str(root.absolute()), str(fast.absolute())]
import coverage as c
from check_audit_merge import incremental

assert Path(c.__file__).absolute() == root.absolute()/'coverage.py'
rows = json.loads(source.read_text())['proposed']
groups = {}
for h, i, a, z, _ in rows:
    groups.setdefault((h[:8], i), []).append((a, z))
files = c.read(186, 'atlas')
sizes = {(h[:8], i): rs[i][1] for h, (_, _, _, _, rs) in files.items()
         for k, i in groups if k == h[:8]}
m = {(h, i): rs for h, i, rs in c.read(186, 'ledger') if (h, i) in groups}
for ex in c.ATLAS_DELTAS:
    for h, i, j, edits in c.checked(ex, 'delta'):
        if j is None and (h, i) in m:
            k = h,i
            m[k] = incremental(m[k], edits, sizes[k])
result=[]
for k, loc in sorted(groups.items()):
    by = {(a, z): label for a, z, label, *_ in m[k]}
    for n, r in enumerate(loc):
        expected = 'topologyBodyBackup.' + ('nativeBodyAtomLE32' if n%2==0 else 'repeatedAtomLE32')
        assert by[r] == expected
        result.append([*k,*r,expected])
assert len(result) == 10
print(json.dumps(result,separators=(',',':')))
