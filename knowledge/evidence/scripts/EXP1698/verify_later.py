"""Verify that post-EXP1684 static deltas miss the selected LocalBodies frames."""
import hashlib
import json
import lzma
from pathlib import Path
import sys

scope = {(q['h'][:8], q['stream'], q['frame']) for q in json.loads(Path(sys.argv[1]).read_text())}
root = Path(sys.argv[2])
assert len(scope) == 289
out = []
for n in range(1685, 1698):
    d = root / f'EXP{n}'
    p = d / 'delta.json.xz'
    if not p.is_file():
        continue
    raw = lzma.decompress(p.read_bytes())
    h = hashlib.sha256(raw).hexdigest()
    assert json.loads((d / 'counts.json').read_text())['deltaSHA256'] == h
    rows = json.loads(raw)
    assert all((k, i, j) not in scope for k, i, j, _ in rows)
    out.append([n, h, len(rows)])
print(json.dumps(out, separators=(',', ':')))
