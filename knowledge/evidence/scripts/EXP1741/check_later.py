"""Verify optional LIMIT tuples and separate pointer spans are disjoint."""
import bisect
import hashlib
import json
from pathlib import Path
import sys

proof, aliases, on_curve, fin, points, chart, line, angle, mixed, scale, aux, spcurve, surface_aux, surface_interval, plane_roles, other_surface, previous, previous_proof = map(Path, sys.argv[1:19])
summary = json.loads(proof.read_bytes())
old = {}
sizes = {}
digests = {}
for code, path in ((1697, aliases), (1700, on_curve), (1704, fin), (1708, points), (1709, chart), (1714, line), (1715, angle), (1719, mixed), (1721, scale), (1725, aux), (1726, spcurve), (1731, surface_aux), (1733, surface_interval), (1735, plane_roles), (1738, other_surface)):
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
def verify(row, ranges):
    for a, z, _ in row:
        j = bisect.bisect_left(ranges, (z, 0))
        assert not j or ranges[j-1][1] <= a
    return sum(z-a for a,z,_ in row)

old_frames = {(q['h'],q['stream'],q['frame']):q for q in json.loads(previous_proof.read_bytes())['frames']}
checked_previous = 0
for line in previous.open():
    h,i,j,row = json.loads(line)
    m = old_frames.pop((h,i,j))
    assert hashlib.sha256(line.rstrip('\n').encode()).hexdigest()==m['assignmentDigest']
    checked_previous += verify(row,old.get((h[:8],i,j),[]))
assert not old_frames and checked_previous == 138016
rows_by_key = {(f['h'], f['stream'], f['frame']): f for f in summary['frames']}
tested = 0
for line in sys.stdin:
    h, stream, frame, spans = json.loads(line)
    p = rows_by_key.pop((h, stream, frame))
    assert hashlib.sha256(line.rstrip('\n').encode()).hexdigest() == p['assignmentDigest']
    rows = old.get((h[:8], stream, frame), [])
    tested += verify(spans,rows)
assert not rows_by_key and tested == summary['counts']['newBytes']
print(json.dumps({'checkedLimitTupleBytes': tested, 'checkedPrior1724Bytes': checked_previous, 'disjointOtherMapBytes': sizes,
                  'otherMapDigests': digests,
                  'combinedResidual': summary['coarseAfter']-sum(sizes.values())},
                 separators=(',', ':'), sort_keys=True))
