"""Reconcile two audited role proposals with the same 289 declared frames."""
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json, lzma, sys

base, output = map(Path, sys.argv[1:])
def verified(n, name):
    directory = base / f'EXP{n}'
    checks = dict(reversed(line.split(maxsplit=1)) for line in (directory / 'SHA256SUMS').read_text().splitlines())
    raw = (directory / name).read_bytes()
    assert sha256(raw).hexdigest() == checks[name]
    return lzma.decompress(raw) if name.endswith('.xz') else raw

raw = verified(1880, 'residual.ndjson.xz')
old = json.loads(verified(1880, 'summary.json'))
assert sha256(raw).hexdigest() == old['residualSHA256'] == 'bbd5a6e6323363da5de87d64c0c4b3932f4c60f84cd0dcfda1819b9413d559f7'
frames = {}
for h, i, j, ranges in map(json.loads, raw.splitlines()):
    assert (h, i, j) not in frames
    frames[h, i, j] = ranges
short = {(h[:8], i, j): (h, i, j) for h, i, j in frames}
assert len(frames) == len(short) == old['frameCount'] == 289

rings = {}
for row in json.loads(verified(1881, 'final-proof.xz')):
    key = tuple(row[k] for k in ('h', 'stream', 'frame'))
    assert key in frames and key not in rings
    roles = {}
    for a, b, field, _, _, _, controls in row['accepted']:
        assert not any(controls) and b - a == 2 and (a, b) not in roles
        roles[a, b] = field
    rings[key] = roles
adds = defaultdict(list)
for h, i, j, rows in json.loads(verified(1881, 'delta.json')):
    for a, b, label, n, kind in rows:
        field = rings[h, i, j].pop((a, b))
        assert label == 'local' + field + '.checkedRingLink' and n == 1881 and kind == 'plain'
        assert field.startswith('GEOMETRIC_OWNER.') or field in ('CONE.geometric_owner', 'CYLINDER.geometric_owner')
        adds[h, i, j].append((a, b, field, 'p', n))
assert set(rings) == set(frames) and not any(rings.values())

chart = {}
for h, i, j, _, _, _, a, b, witness, _, slots in json.loads(verified(1882, 'audit.json'))['records']:
    [side] = slots
    key = short[h, i, j]
    assert a < b and (b - a) % 32 == 0
    assert witness[2 * side] and witness[2 * side + 1]
    taken = {a + 32 * row + 8 * col for col, observations in enumerate(witness) for row, *_ in observations}
    for pos in range(a + 16 * side, b, 32):
        for c in (0, 1):
            start = pos + 8 * c
            if start not in taken:
                assert (key, start) not in chart
                chart[key, start] = f'intersectionData.sampledSupport{side}Component{c}BE64'
for h, i, j, rows in json.loads(verified(1882, 'delta.json')):
    key = short[h, i, j]
    for a, b, label, n, kind in rows:
        assert chart.pop((key, a)) == label and n == 1882 and kind == 'plain' and b - a == 8
        adds[key].append((a, b, 'INTERSECTION_DATA.values', 'f', n))

before, after, admitted = Counter(), Counter(), Counter()
with output.open('x') as f:
    for (h, i, j), ranges in frames.items():
        prior = [row[0] for row in ranges]
        assert ranges == sorted(ranges) and all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:]))
        slots = sorted(adds[h, i, j])
        assert all(a[1] <= b[0] for a, b in zip(slots, slots[1:]))
        local = defaultdict(list)
        for a, b, field, fmt, source in slots:
            v = bisect_right(prior, a) - 1
            assert v >= 0 and ranges[v][0] <= a < b <= ranges[v][1]
            assert ranges[v][2:] == [field, fmt]
            local[v].append((a, b))
            admitted[source] += b - a
        left = []
        for v, (a, b, field, fmt) in enumerate(ranges):
            before[field + '|' + fmt] += b - a
            cursor = a
            for first, last in local[v]:
                if cursor < first:
                    left.append([cursor, first, field, fmt])
                cursor = last
            if cursor < b:
                left.append([cursor, b, field, fmt])
        for a, b, field, fmt in left:
            after[field + '|' + fmt] += b - a
        f.write(json.dumps([h, i, j, left], separators=(',', ':')) + '\n')

for (key, pos), _ in chart.items():
    assert all(b <= pos or pos + 8 <= a for a, b, *_ in frames[key])
assert len(chart) == 4 and admitted == {1881: 414, 1882: 3504}
assert before == old['remainingByDeclaredField']
assert sum(before.values()) - sum(admitted.values()) == sum(after.values())
print(json.dumps(dict(before=sum(before.values()), remaining=sum(after.values()), frameCount=len(frames),
    priorSHA256=old['residualSHA256'], residualSHA256=sha256(output.read_bytes()).hexdigest(),
    addedByExperiment=admitted, remainingByDeclaredField=after), sort_keys=True, separators=(',', ':')))
