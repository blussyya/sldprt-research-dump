"""EXP-322. Check saved spline controls against independent native curves."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 187, 307)]
from arrays import inputs, u32
from spline_native_checks import match, native_parts

POINT_TOL = 1e-9
KNOT_TOL = 1e-12


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def mul(v, k):
    return tuple(x * k for x in v)


def norm(v):
    return math.sqrt(dot(v, v))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def basis(points, seed):
    a, b, c = seed
    v = sub(points[b], points[a])
    n = norm(v)
    if n <= POINT_TOL:
        return None
    x = mul(v, 1 / n)
    w = sub(points[c], points[a])
    perpendicular = sub(w, mul(x, dot(x, w)))
    m = norm(perpendicular)
    if m <= POINT_TOL:
        return None
    y = mul(perpendicular, 1 / m)
    return x, y, cross(x, y)


def seeds(points):
    a = 0
    b = max(range(len(points)), key=lambda j: math.dist(points[a], points[j]))
    direction = sub(points[b], points[a])
    c = max(range(len(points)), key=lambda j: norm(cross(direction, sub(points[j], points[a]))))
    return a, b, c


def align(stored, native, seed, sample):
    native_frame = basis(native, seed)
    if native_frame is None:
        return None
    a = seed[0]
    predicted = [tuple(sum(u[l] * x for u, x in zip(native_frame, p)) + native[a][l]
                       for l in range(3)) for p in sample]
    err = [math.dist(p, q) for p, q in zip(predicted, native)]
    independent = [j for j, p in enumerate(stored)
                   if min(math.dist(p, stored[k]) for k in seed) > POINT_TOL]
    return err, independent, predicted


def geometry(b, p, n):
    k = struct.unpack_from(f'<{n}d', b, p + 4)
    q = p + 4 + 8 * n
    count = u32(b, q)
    stop = q + 4 + 24 * count
    pts = list(struct.iter_unpack('<3d', b[q + 4:stop]))
    mode = u32(b, stop + 4)
    count2, tail = (u32(b, stop + 16), stop + 20) if mode == 0xffffffff else (mode, stop + 8)
    end = tail + 20 + 8 * count2
    return p, q, stop, tail, end, n - count - 1, k, pts, mode, struct.unpack_from(f'<{count2}d', b, tail + 20)


def main(root, maps, bounds, reader, dest):
    wanted = defaultdict(list)
    packed = json.loads(gzip.decompress(bounds.read_bytes()))
    for d, s, _, _, p, n, *_ in packed:
        if n:
            wanted[d, s].append((p, n))
    c = Counter()
    by_code = defaultdict(Counter)
    runner = BASE / 'EXP307/native_spline_records.js'
    saved, failures = [], []
    maximum = 0.
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        sources = [s for s in f['streams'] if (d, s['id']) in wanted]
        if not sources:
            continue
        c['files'] += 1
        records = native_parts(f, runner, reader)
        c['filesWithNativeCurves'] += bool(records)
        c['nativeCandidates'] += len(records)
        for s in sources:
            for p, n in wanted.pop((d, s['id'])):
                g = geometry(s['data'], p, n)
                degree, knots, stored, mode, weights = g[5:]
                group = by_code[code]
                group['storedArrays'] += 1
                direct = any(match(g, r) for r in records)
                group['storedFrameMatches'] += direct
                seed = seeds(stored)
                frame = basis(stored, seed)
                sample = None
                if frame is not None:
                    sample = [[dot(u, sub(x, stored[seed[0]])) for u in frame] for x in stored]
                compatible = False
                successes, untested = [], []
                for stream, part, j, deg, dim, k, values, _, _ in records:
                    if deg != degree or len(values) != len(stored) * dim or len(k) != len(knots):
                        continue
                    if (dim == 4) != (mode == 0xffffffff) or dim not in (3, 4):
                        continue
                    control = [values[p:p + dim] for p in range(0, len(values), dim)]
                    if dim == 4 and any(x[3] <= 0 for x in control):
                        continue
                    for reverse in (False, True):
                        pnt = control[::-1] if reverse else control
                        other_knots = [k[-1] + k[0] - t for t in reversed(k)] if reverse else k
                        width, native_width = knots[-1] - knots[0], other_knots[-1] - other_knots[0]
                        if not width or not native_width:
                            continue
                        ae = max(abs((a - knots[0]) / width - (b - other_knots[0]) / native_width)
                                 for a, b in zip(knots, other_knots))
                        if ae > KNOT_TOL:
                            continue
                        if dim == 4 and max(abs(t[3] / pnt[0][3] - w / weights[0])
                                            for t, w in zip(pnt, weights)) > KNOT_TOL:
                            continue
                        compatible = True
                        if sample is None:
                            continue
                        native = [tuple(x / v[3] for x in v[:3]) if dim == 4 else tuple(v) for v in pnt]
                        checked = align(stored, native, seed, sample)
                        if checked is None:
                            continue
                        e, independent, predicted = checked
                        if max(e) > POINT_TOL:
                            continue
                        row = [stream, part, j, reverse, max(e), len(independent),
                               max(abs(a - b) for a, b in zip(knots, other_knots))]
                        if not independent:
                            untested.append(row)
                            continue
                        chosen = independent[0]
                        wrong = tuple(x + (1e-8 if l == 0 else 0)
                                      for l, x in enumerate(native[chosen]))
                        control_error = math.dist(wrong, predicted[chosen])
                        maximum = max(maximum, max(e[i] for i in independent))
                        group['matchedNativeRecords'] += 1
                        group['perturbedWithheldRejected'] += control_error > POINT_TOL
                        successes.append(row + [max(e[i] for i in independent), control_error])
                group['compatibleCurveStructure'] += compatible
                group['matchesAfterRigidFit'] += bool(successes)
                group['matchesWithRawKnotValues'] += any(r[6] <= KNOT_TOL for r in successes)
                group['fitWithNoDistinctControlToCheck'] += bool(untested and not successes)
                if not successes:
                    failures.append([d[:8], s['id'], code, p, degree, len(stored),
                                     compatible, direct, bool(untested)])
                saved.append([d, s['id'], code, p, degree, len(stored), direct, seed,
                              sorted(successes), sorted(untested)])
    assert not wanted
    for subcounts in by_code.values():
        c.update(subcounts)
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=c, byCode=by_code, maxWithheldMetres=maximum,
                          withoutVerifiedFit=sorted(failures),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
