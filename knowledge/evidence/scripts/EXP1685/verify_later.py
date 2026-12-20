"""Check subsequent static edits against the already pinned EXP1681 scope."""
import hashlib
import json
import lzma
from pathlib import Path
import sys

scope = {(q['h'][:8], q['stream'], q['frame']) for q in json.loads(Path(sys.argv[1]).read_text())}
root = Path(sys.argv[2])
audit = []
assert len(scope) == 289
for n in (1682, 1683, 1684):
    d = root / f'EXP{n}'
    data = lzma.decompress((d / 'delta.json.xz').read_bytes())
    h = hashlib.sha256(data).hexdigest()
    assert json.loads((d / 'counts.json').read_text())['deltaSHA256'] == h
    rows = json.loads(data)
    assert all((h0, i, j) not in scope for h0, i, j, _ in rows)
    audit.append([n, h, len(rows)])
print(json.dumps(audit, separators=(',', ':')))
