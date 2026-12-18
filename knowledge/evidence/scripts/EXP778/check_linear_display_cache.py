from bisect import bisect_right
from collections import Counter, defaultdict
import json
import lzma
import math
import re
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 195, 172, 203, 191)]
from arrays import inputs
from databases import database
from feature_nodes import candidates, features_tag, xml
from manager import headers
from parameters import short

LENGTH = 1e-9
SCALAR = 1e-12
VALUES = {15000: (213, 285), 16000: (213, 285), 17000: (213, 285),
          18000: (214, 286), 19000: (214, 286)}
wanted = defaultdict(list)
with lzma.open(BASE / 'EXP735' / 'original-vector-offsets.json.xz') as f:
    for d, i, c, a, q, z, *_ in json.load(f)['rows']:
        wanted[d, i].append((a, z))
parts = {d for d, i in wanted}
out = []
fields = []
geometry = Counter()
controls = Counter()
by = Counter()


def xyz(b, a):
    return struct.unpack_from('<3d', b, a)


def projected(a, b, direction):
    x, y, _ = [t - s for s, t in zip(a, b)]
    return abs(-x * direction[1] + y * direction[0])


for f in inputs(*map(Path, sys.argv[1:3])):
    digest, code = f['sha'][:8], f['version']
    if digest not in parts or code not in VALUES:
        continue
    streams = {s['type']: s for s in f['streams']}
    source = streams.get('PMISemanticDataDB')
    key = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
    manager = streams.get('CMgrHdr2')
    if not source or not key or not manager:
        continue
    active, = [r[4] for r in headers(manager['data'], code)[0] if r[3]]
    active_stream = [s for s in f['streams']
                     if re.fullmatch(rf'(Contents/)?Config-{active}-ResolvedFeatures', s['name'])]
    if len(active_stream) != 1:
        continue
    s, = active_stream
    i, b = s['id'], s['data']
    picks = wanted.get((digest, i), ())
    if not picks:
        continue
    pmi = defaultdict(set)
    for v in database(source, Counter())[0].values():
        if b'cadText' not in v or len(v.get(b'dimItems', [])) != 1:
            continue
        item = v[b'dimItems'][0]
        label = v[b'cadText'].decode('utf8')
        value = item.get(b'value')
        if isinstance(value, (int, float)) and math.isfinite(value) and abs(value) > LENGTH:
            pmi[label].add((item[b'dimSubType'].decode(), float(value)))
    names = {(int(n.get('id')), n.get('Name')) for n in xml(key) if n.get('id') and n.get('Name')}
    tag = features_tag(b)
    nodes = sorted((a, n, s) for a, _, n, s in candidates(b, tag) if (n, s) in names)
    starts = [r[0] for r in nodes]
    params = defaultdict(dict)

    def owner(a):
        j = bisect_right(starts, a) - 1
        return nodes[j] if j >= 0 else (None, None, None)

    for a, _, offset, name in short(b, tag, code):
        _, n, feature = owner(a)
        if n is None:
            continue
        witness = pmi[name + '@' + feature]
        if len(witness) != 1:
            continue
        subtype, value = next(iter(witness))
        if subtype != 'Linear':
            continue
        x, = struct.unpack_from('<d', b, offset)
        if abs(x - value) <= SCALAR:
            params[n][offset] = (a, name, value)
    for a, z in picks:
        if z - a != 310:
            continue
        _, n, _ = owner(a)
        ps = params.get(n, {})
        same = [a - width for width in VALUES[code] if a - width in ps]
        if len(same) != 1:
            continue
        offset, = same
        p, name, value = ps[offset]
        A, B, vector = xyz(b, a + 56), xyz(b, a + 104), xyz(b, a)
        depth = abs(B[2] - A[2])
        error = abs(projected(A, B, vector) - value)
        distance_error = abs(math.dist(A, B) - value)
        eq_a = b[a + 56:a + 80] == b[a + 80:a + 104]
        eq_b = b[a + 104:a + 128] == b[a + 128:a + 152]
        oblique = sum(abs(x) > SCALAR for x in vector) > 1
        fits = error <= LENGTH
        assert eq_a and eq_b and depth <= LENGTH and fits
        geometry['sameProjectedLength'] += fits
        geometry['sameDirectLength'] += distance_error <= LENGTH
        geometry['projectedExact'] += not error
        geometry['bothPointsCopied'] += eq_a and eq_b
        geometry['obliqueNormal'] += oblique
        geometry['coincidentOtherNamedDimension'] += any(
            abs(other - value) <= LENGTH for o, (_, label, other) in ps.items()
            if o != offset and label != name)
        for shift in (-4, -2, 2, 4):
            controls[f'anchors{shift:+}'] += abs(projected(
                xyz(b, a + 56 + shift), xyz(b, a + 104 + shift), vector) - value) <= LENGTH
            controls[f'scalar{shift:+}'] += abs(struct.unpack_from('<d', b, offset + shift)[0] - value) <= SCALAR
        dx = B[0] - A[0]
        dy = B[1] - A[1]
        controls['alongStoredVector'] += abs(abs(dx * vector[0] + dy * vector[1]) - value) <= LENGTH
        shifted = (B[0] - 1e-6 * vector[1], B[1] + 1e-6 * vector[0], B[2])
        controls['oneMicrometreShift'] += abs(projected(A, shifted, vector) - value) <= LENGTH
        by[code, a - offset] += 1
        out.append([digest, i, code, n, p, offset, a, error, distance_error, oblique])
        fields.append([digest, i, a, a + 24, 'linearAxisNormalXY'])
        for rel, role in ((56, 'linearAnchorA'), (80, 'linearAnchorCopyA'),
                          (104, 'linearAnchorB'), (128, 'linearAnchorCopyB')):
            fields.append([digest, i, a + rel, a + rel + 24, role])
assert geometry['sameProjectedLength'] == 258
assert len({r[0] for r in out}) == 43 and not any(controls.values())
print(json.dumps(dict(by=[[list(k), v] for k, v in sorted(by.items())],
                      geometry=geometry, controls=controls, rows=sorted(out),
                      fields=sorted(fields)), indent=2, sort_keys=True))
