from fractions import Fraction as Q
from hashlib import sha256
from math import inf, isqrt, nextafter
from pathlib import Path
import json
import lzma
import struct
import sys

S, E, T = [Path(arg) for arg in sys.argv[1:4]]


def words(encoded):
    return [encoded[i:i + 16] for i in range(0, len(encoded), 16)]


def val(word):
    return Q(struct.unpack('>d', bytes.fromhex(word))[0])


def cell(word):
    x = float(val(word))
    if not x:
        tiny = Q(1, 1 << 1075)
        return (-tiny, Q(0)) if word.startswith('8') else (Q(0), tiny)
    return (Q(nextafter(x, -inf)) + Q(x)) / 2, (Q(nextafter(x, inf)) + Q(x)) / 2


def exact(word):
    x = val(word)
    return x, x


def plus(a, b):
    return a[0] + b[0], a[1] + b[1]


def minus(a, b):
    return a[0] - b[1], a[1] - b[0]


def times(a, b):
    v = [x * y for x in a for y in b]
    return min(v), max(v)


def div(a, b):
    assert b[0] * b[1] > 0
    return times(a, (1 / b[1], 1 / b[0]))


def square(a):
    l, h = [x * x for x in a]
    return (Q(0) if a[0] <= 0 <= a[1] else min(l, h), max(l, h))


def sqrt_rational(q):
    assert q > 0
    B = 1 << 192
    k = isqrt((q.numerator * B * B) // q.denominator)
    a, b = Q(k, B), Q(k + 1, B)
    assert a * a <= q < b * b
    return (a, a) if a * a == q else (a, b)


def root(a):
    return sqrt_rational(a[0])[0], sqrt_rational(a[1])[1]


def total(intervals):
    x = (Q(0), Q(0))
    for a in intervals:
        x = plus(x, a)
    return x


def dot(a, b):
    return total(times(x, y) for x, y in zip(a, b, strict=True))


def parse(raw, read):
    return [tuple(read(x) for x in words(field)) for field in raw]


def point_geom(x, support, geom_read):
    _, kind, raw = support
    O, N, *k = parse(raw, geom_read)
    d = tuple(minus(a, b) for a, b in zip(x, O, strict=True))
    if kind == 'PLANE':
        return dot(d, N)
    norm2 = total(square(a) for a in N)
    z = dot(d, N)
    rad2 = minus(total(square(a) for a in d), div(square(z), norm2))
    if kind == 'CYLINDER':
        assert len(k) == 1 and k[0][0][0] > 0
        return minus(rad2, square(k[0][0]))
    assert kind == 'CONE' and len(k) == 3
    rad = plus(k[0][0], times(div(z, root(norm2)), div(k[1][0], k[2][0])))
    assert rad[0] > 0
    return minus(rad2, square(rad))


def polarity(a):
    return 1 if a[0] > 0 else -1 if a[1] < 0 else 0


def bin_floor(v):
    assert v > 0
    h = v.numerator.bit_length() - v.denominator.bit_length()
    return h - (Q(2) ** h > v)


def describe(a):
    s = polarity(a)
    return [s, bin_floor(min(map(abs, a))) if s else None,
            bin_floor(max(map(abs, a))) if a != (0, 0) else None]


def common(a, b):
    return tuple((max(x[0], y[0]), min(x[1], y[1])) for x, y in zip(a, b, strict=True))


def same_cell(a, b):
    if a == b:
        return 'same word'
    ca, cb = cell(a), cell(b)
    c, d = common([ca], [cb])[0]
    if c > d:
        return 'strict gap'
    if val(a) == val(b):
        assert val(a) == 0 and c == d == 0
        return 'signed zero'
    assert c == d and (int(a, 16) & 1) != (int(b, 16) & 1)
    return 'one midpoint owner'


def assertions():
    a, b, c = '3ff0000000000000', '3ff0000000000001', '3ff0000000000002'
    assert same_cell(a, a) == 'same word'
    assert same_cell(a, b) == same_cell(b, c) == 'one midpoint owner'
    assert same_cell(a, c) == 'strict gap'
    assert same_cell('0000000000000000', '8000000000000000') == 'signed zero'
    assert polarity(square((Q(-1), Q(1)))) == 0
    assert root((Q(1), Q(4))) == (1, 2)


assertions()
O = json.loads((E / 'original.json').read_bytes())
old = {r['curve']: r for r in O['rows']}
net, = json.loads((S / 'EXP2352' / 'net.json').read_bytes())['firstRefusals']
result = []
for mode in ('original', 'net'):
    r, = json.loads((T / mode).read_bytes())
    h = r['h']
    with lzma.open(S / 'EXP2271' / (mode + '.json.xz')) as z:
        pin, = (q for q in json.load(z) if q['h'] == h)
    assert all(r[k] == pin[k] for k in ('group', 'code', 'config', 'status', 'digest', 'streamDigest'))
    rows = []
    for x in r['cases']:
        a, b, _, _ = x['observations']
        A, B = parse([a, b], cell)
        j = common(A, B)
        shared = all(lo <= hi for lo, hi in j)
        single = [same_cell(u, v) for u, v in zip(words(a), words(b), strict=True)]
        W = [s[2] for s in x['support']]
        sig = dict(fourXYZ=sha256(bytes.fromhex(''.join(x['observations']))).hexdigest(),
                   carrierWords=sha256(bytes.fromhex(''.join(w for s in W for w in s))).hexdigest(),
                   chartParameterWords=sha256(bytes.fromhex(''.join(x['chartWords']))).hexdigest())
        if mode == 'original':
            q = old.pop(x['id'])
            assert (x['chart'], x['count'], x['endOffset'], x['limitOffset'], sig) == tuple(q[k] for k in
                   ('chart', 'count', 'terminalOffset', 'limitOffset', 'sameWordCheck'))
            assert q['disjointXYZCells'] != shared
        else:
            q = net[4]
            assert (h, r['code'], r['config']) == tuple(net[:3])
            assert (x['id'], x['chart'], x['count'], x['endOffset'], x['limitOffset'], x['edge']) == (q[0], q[2], q[3], q[4], q[7], q[15])
        cubes = {}
        for k, box in [('terminal saved word', parse([a], exact)[0]),
                       ('limit saved word', parse([b], exact)[0]),
                       ('terminal closed cell', A), ('limit closed cell', B)] + ([('joint closed cell', j)] if shared else []):
            cubes[k] = [{name: describe(point_geom(box, s, read)) for name, read in
                         [('literal support', exact), ('support cells', cell)]} for s in x['support']]
        faces = [None if f is None else dict(fin=f['fin'], face=f['face'], support=f['support'],
                  matchesChartSupport=f['support'] in [u[0] for u in x['support']],
                  pointMatchesEitherEnd=f['words'] in (a, b),
                  pointClosedCellCarries=[[describe(point_geom(parse([f['words']], cell)[0], s, read))
                                         for read in (exact, cell)] for s in x['support']]) for f in x['faces']]
        d = total(square(minus(u, v)) for u, v in zip(*parse([a, b], exact), strict=True))
        assert d[0] == d[1] > 0 and any(i in ('strict gap', 'one midpoint owner') for i in single)
        rows.append(dict(identity=[x[k] for k in ('id', 'chart', 'count', 'endOffset', 'limitOffset')],
                         supports=[u[:2] for u in x['support']], obsDigest=sig, intersectingClosedBoxes=shared,
                         sameRNERounding=single, relativeSquaredMetresBin=bin_floor(d[0]),
                         boxes=cubes, directEdge=x['edge'], finSupportChecks=faces))
    assert len(rows) == (6 if mode == 'original' else 1)
    result.append(dict(group=mode, **{k:r[k] for k in ('h', 'code', 'config', 'digest', 'streamDigest')}, rows=rows))
assert not old
print(json.dumps(result, sort_keys=True, separators=(',', ':')))
