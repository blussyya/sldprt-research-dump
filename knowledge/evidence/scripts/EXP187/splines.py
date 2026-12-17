"""EXP-187. Read the handles and curve arrays after the sketch spline prefix."""
import bisect
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183, 184, 185)]
from arrays import arrays, inputs, u16, u32
from flags import gather
from later import extra

MODES = (0, 0xffffffff)
EPSILON = 1e-9  # metres


def payload(b, end, limit, points, check_repeated_knots=True):
    p = end+2
    tag = u16(b, p)
    p += 2
    declaration = None
    if tag == 0:
        return None
    if tag == 0xffff:
        version, n = struct.unpack_from('<HH', b, p)
        assert version == 1
        declaration = b[p+4:p+4+n].decode('ascii')
        assert declaration in ('modifSplineList_c', 'cptsSplineList_c')
        p += 4+n
    else:
        assert tag >= 0x8000

    count = u16(b, p)
    start = p
    p += 2
    assert 0 < count and p+12*count+90 <= limit
    handles = []
    for i in range(count):
        kind, idx, signed, word = struct.unpack_from('<HHiI', b, p)
        assert kind >= 0x8000 and idx < len(points) and signed == -1 and word == 0
        handles.append(idx)
        p += 12
    curve = p+86
    n = u32(b, curve)
    if n == 0:
        return start, p, handles, declaration, None
    q = curve+4+8*n
    assert q+4 <= limit
    knots = struct.unpack_from(f'<{n}d', b, curve+4)
    nc = u32(b, q)
    stop = q+4+24*nc
    assert stop+12 <= limit
    control = list(struct.iter_unpack('<ddd', b[q+4:stop]))
    degree = len(knots)-len(control)-1
    assert 0 < degree <= 7 and all(math.isfinite(v) for v in knots)
    assert all(a <= z for a, z in zip(knots, knots[1:]))
    assert knots[degree] < knots[-degree-1]
    assert all(math.isfinite(v) for xyz in control for v in xyz)

    mode = u32(b, stop+4)
    size, offset = (u32(b, stop+16), stop+20) if mode == MODES[1] else (mode, stop+8)
    assert u32(b, offset) == 2 and offset+20+size*8 <= limit
    bounds = struct.unpack_from('<dd', b, offset+4)
    assert bounds == (knots[degree], knots[-degree-1])
    tail = offset+20+size*8
    values = struct.unpack_from(f'<{size}d', b, offset+20)
    if mode not in MODES and check_repeated_knots:
        assert values == knots[2:-2]
    if mode == MODES[1]:
        assert size == nc and all(math.isfinite(v) and v > 0 for v in values)
    return start, p, handles, declaration, (curve, q, stop, offset, tail, degree, knots, control,
                                              mode, values)


def evaluate(knots, control, degree, u):
    k = min(bisect.bisect_right(knots, u)-1, len(control)-1)
    if u == knots[len(control)]:
        k = bisect.bisect_left(knots, u)-1
    w = [list(xyz) for xyz in control[k-degree:k+1]]
    for row in range(1, degree+1):
        for col in range(degree, row-1, -1):
            lo = k-degree+col
            width = knots[lo+degree+1-row]-knots[lo]
            t = (u-knots[lo])/width if width else 0
            w[col] = [(1-t)*a+t*b for a, b in zip(w[col-1], w[col])]
    return w[-1]


def main(root, maps, output):
    old = json.loads((BASE/'EXP185/counts.json').read_text())
    expected = {(d, i, a): x for d, i, a, x in old['excess']}
    counts = defaultdict(Counter)
    raw, misses, surplus = [], [], []
    for f in inputs(root, maps):
        d, code = f['sha'][:8], f['version']
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i = s['data'], s['id']
            for a, z, pts, lines, arcs, declared in arrays(b, code):
                xy = [(*struct.unpack_from('<dd', b, p+2), 0) for _, _, _, p, _, _ in pts]
                use, added = Counter(), Counter()
                for kind, h, word, l, r, centre, end in gather(b, z, code, lines, arcs):
                    if word & 1:
                        continue
                    use.update((l, r))
                    if centre is not None:
                        use[centre] += 1
                    if kind == 'ellipse':
                        added.update(struct.unpack_from('<4H', b, end+2))
                        raw.append([d, i, a, kind, h, end, end+10])
                        counts[d]['ellipseAxisReferences'] += 4
                if b[z:z+30] != bytes(30):
                    more = extra(b, z, code)
                    if more[0][1] == z+12:
                        for h, (_, begin, end, point, flags, _) in enumerate(more):
                            limit = more[h+1][1] if h+1 < len(more) else len(b)
                            c = counts[d]
                            c['records'] += 1
                            data = payload(b, end, limit, pts)
                            if data is None:
                                c['nullLists'] += 1
                                raw.append([d, i, a, 'null', h, end+2, end+4])
                                continue
                            start, p, idx, name, curve = data
                            c['references'] += len(idx)
                            c['classDeclarations'] += name is not None
                            assert idx[0] == u16(b, point) and idx[-1] == u16(b, point+2)
                            c['slotAsEntityIdMiss'] += sum(u32(b, pts[j][1]+6) != j for j in idx)
                            if not (u32(b, flags) & 1):
                                added.update(idx[1:-1])
                            raw.append([d, i, a, 'handles', h, start, p, idx, name])
                            if curve is None:
                                c['noKnots'] += 1
                                continue
                            q, ctrl, stop, off, tail, degree, k, cp, mode, values = curve
                            c[f'degree{degree}'] += 1
                            c[f'extraMode{mode}'] += 1
                            if mode == MODES[1]:
                                c['nonUnitExtraValues'] += any(v != 1 for v in values)
                            for j in range(len(idx)):
                                v = set(k[degree:-degree])
                                x = xy[idx[j]]
                                results = [evaluate(k, cp, degree, t) for t in v]
                                dist = min(math.dist(x, y) for y in results)
                                c['curvePointChecks'] += 1
                                if dist > EPSILON:
                                    misses.append([d, i, a, h, j, dist])
                                else:
                                    c['matches'] += 1
                                c['controlPointMatches'] += min(math.dist(x, y) for y in cp) <= EPSILON
                            raw.extend([[d, i, a, 'knotsAndControl', h, q, stop, ctrl, degree],
                                        [d, i, a, 'endParameters', h, off, off+20],
                                        [d, i, a, 'extraArray', h, off+20, tail, mode]])
                x = [[j, u16(b, p+20), use[j]]
                     for j, (_, _, _, p, _, _) in enumerate(pts) if u16(b, p+20) != use[j]]
                assert x == expected.pop((d, i, a), [])
                y = []
                for j, stored, prior in x:
                    n = prior+added[j]
                    assert n <= stored
                    if n != stored:
                        y.append([j, stored, n])
                    else:
                        counts[d]['usesReconciled'] += 1
                assert not set(added)-{j for j, _, _ in x}
                if y:
                    surplus.append([d, i, a, y])
    assert not expected
    assert sum(c['usesReconciled'] for c in counts.values()) == 286
    assert len(misses) == 6
    data = json.dumps(raw, separators=(',', ':')).encode()
    output.write_bytes(gzip.compress(data, mtime=0))
    print(json.dumps(dict(byFile=counts, curvePointMisses=misses, excessUses=surplus,
                          rangesSHA256=hashlib.sha256(data).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
