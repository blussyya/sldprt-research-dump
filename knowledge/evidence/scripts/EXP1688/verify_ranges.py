"""Verify the exact residual lines against the compact EXP1688 census."""
import hashlib
import json
import lzma
from pathlib import Path
import sys

proof = json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))
expected = {(r['h'], r['stream'], r['frame']): r for r in proof['frames']}
ordered = hashlib.sha256()
for key in sorted(expected):
    ordered.update((expected[key]['residualDigest']+'\n').encode())
assert ordered.hexdigest() == proof['orderedResidualDigest']
n = total = 0
for line in sys.stdin:
    raw = line.rstrip('\n')
    h, i, j, ranges = json.loads(raw)
    p = expected.pop((h, i, j))
    assert hashlib.sha256(raw.encode()).hexdigest() == p['residualDigest']
    assert len(ranges) == p['residualSpans']
    cursor = size = 0
    for a, z, declared, kind in ranges:
        assert cursor <= a < z <= p['bytes'] and isinstance(declared, str) and isinstance(kind, str)
        size += z-a
        cursor = z
    assert size == p['coarseLeft']
    total += size
    n += len(ranges)
assert not expected and total == proof['counts']['remaining']
print(json.dumps({'residualSpans':n,'bytes':total,'orderedResidualDigest':ordered.hexdigest()}, separators=(',', ':')))
