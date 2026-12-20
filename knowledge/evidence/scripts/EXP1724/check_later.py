"""Verify optional attribute and separate pointer spans are disjoint."""
import bisect
import hashlib
import json
from pathlib import Path
import sys

proof, aliases, on_curve, fin, points, chart, line, angle, mixed, scale = map(Path, sys.argv[1:11])
summary = json.loads(proof.read_bytes())
old = {}
sizes = {}
digests = {}
for code, path in ((1697, aliases), (1700, on_curve), (1704, fin), (1708, points), (1709, chart), (1714, line), (1715, angle), (1719, mixed), (1721, scale)):
    raw = path.read_bytes()
    digests[code] = hashlib.sha256(raw).hexdigest()
    sizes[code] = 0
    for h, stream, frame, spans in json.loads(raw):
        rows = old.setdefault((h, stream, frame), [])
        for a, z, label, experiment, before in spans:
            assert a < z and experiment == code and before == 'plain'
            sizes[code] += z - a
            rows.append((a, z))
for rows in old.values():
    rows.sort()
    assert all(q[1] <= r[0] for q, r in zip(rows, rows[1:]))
rows_by_key = {(f['h'], f['stream'], f['frame']): f for f in summary['frames']}
tested = 0
for line in sys.stdin:
    h, stream, frame, spans = json.loads(line)
    p = rows_by_key.pop((h, stream, frame))
    assert hashlib.sha256(line.rstrip('\n').encode()).hexdigest() == p['assignmentDigest']
    rows = old.get((h[:8], stream, frame), [])
    for a, z, _ in spans:
        j = bisect.bisect_left(rows, (z, 0))
        assert not j or rows[j-1][1] <= a
        tested += z - a
assert not rows_by_key and tested == summary['counts']['newBytes']
print(json.dumps({'checkedAttributeChainBytes': tested, 'disjointOtherMapBytes': sizes,
                  'otherMapDigests': digests,
                  'combinedResidual': summary['coarseAfter']-sum(sizes.values())},
                 separators=(',', ':'), sort_keys=True))
