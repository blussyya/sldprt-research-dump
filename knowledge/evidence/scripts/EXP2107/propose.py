"""Assign only the previously coarse word on the witnessed sweep side."""
from collections import defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

scripts = Path(sys.argv[1])
proof = json.load(sys.stdin)
prior = lzma.decompress((scripts/'EXP2029/residual.ndjson.xz').read_bytes())
assert sha256(prior).hexdigest() == '3b8f751783dd29879692b12baa8a107c0582658dd61719f99b7c2ef1b64d2fbf'
residual = {(h, s, f): spans for h, s, f, spans in map(json.loads, prior.splitlines())}
cohorts = json.loads(lzma.decompress((scripts/'EXP2101/proof.json.xz').read_bytes()))
assert len(residual) == 289 and cohorts['remainingBytes'] == 70816
chart = {tuple(row[:3]): row[3:] for row in cohorts['scope']}
prior_chart = defaultdict(list)
for h, s, f, spans in json.loads((scripts/'EXP2084/delta.json').read_bytes()):
    prior_chart[h, s, f].extend((a, b) for a, b, *_ in spans)
out = defaultdict(list)
assert len(proof['witnesses']) == 4
for row in proof['witnesses']:
    key = tuple(row['key'])
    a = row['uOffset']
    typ = ['SWEPT_SURF', 'PLANE'][::1 if row['surfaceOrder'] == 0 else -1]
    digest, spans = chart[key]
    assert digest == row['expandedDigest']
    [extent] = [g for g in spans if g[0] < a+16 and a < g[1]]
    assert extent[:7] == [a, a+8, 4, typ, row['curve'], row['companion'], row['chart']]
    [original] = [g for g in residual[key] if g[0] < a+8 and a < g[1]]
    assert original[0] <= a < a+8 <= original[1]
    assert original[2:] == ['INTERSECTION_DATA.values', 'f']
    assert all(not (a < b1 and a1 < a+8) for a1, b1 in prior_chart[key])
    out[key].append([a, a+8, 'localChart.sweptSectionUWitnessBE64', 2107, 'plain'])
[[key, ranges]] = out.items()
ranges.sort()
assert len(ranges) == 4 and all(a[1] <= b[0] for a,b in zip(ranges,ranges[1:]))
assert sum(b-a for a,b,*_ in ranges)==32
print(json.dumps([[*key, ranges]], separators=(',', ':')))
