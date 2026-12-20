"""Build the checked expanded-only atlas proposal from on-demand span rows."""
import hashlib
import json
from pathlib import Path
import sys

scope, proof = (json.loads(Path(p).read_text()) for p in sys.argv[1:3])
number = int(sys.argv[3])
keys = {(r['h'], r['stream'], r['frame']): r for r in scope}
expected = {(r['h'], r['stream'], r['frame']): r for r in proof['frames'] if 'assignmentDigest' in r}
assert len(keys) == len(scope) and expected.keys() == keys.keys()
out = []
total = spans = 0
for line in sys.stdin:
    raw = line.rstrip('\n')
    h, i, j, rows = json.loads(raw)
    key = h, i, j
    r, p = keys.pop(key), expected.pop(key)
    assert hashlib.sha256(raw.encode()).hexdigest() == p['assignmentDigest']
    assert len(rows) == p['spans']
    edits = []
    at = left = count = 0
    for a, z, label, node, method in rows:
        assert at <= a < z <= r['bytes'] and label.startswith('localTopology.') and node > 0
        while r['labels'][left][1] <= a:
            left += 1
        x, y, prior, *_ = r['labels'][left]
        assert x <= a < z <= y and prior == 'plain'
        edits.append([a, z, label, number, prior])
        count += z-a
        at = z
    assert count == p['take']
    if edits:
        out.append([h[:8], i, j, edits])
    total += count
    spans += len(edits)
assert not keys and not expected
assert total == proof['counts']['mappedPlainBytes'] and spans == proof['counts']['mappedSpans']
print(json.dumps(sorted(out), separators=(',', ':')))
