"""EXP-309. Compare held-out sketch splines before and after placement."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 184, 187, 307)]
from arrays import arrays, inputs, u16
from later import PATTERN, extra
from spline_native_checks import match, native_parts
from splines import evaluate, payload

CASE = 'a7de53e2'
ROTATION = 74029
METRES = 1e-9
KNOT_TOL = 1e-12


def matmul(matrix, point):
    return tuple(sum(a * x for a, x in zip(row, point)) for row in matrix)


def curve_rows(f):
    for s in f['streams']:
        if s['type'] != 'Config-N-ResolvedFeatures':
            continue
        b = s['data']
        for a, z, points, *_ in arrays(b, f['version']):
            if b[z:z + 30] == bytes(30) or PATTERN.match(b, z + 20) is None:
                continue
            try:
                records = extra(b, z, f['version'])
            except (AssertionError, IndexError, struct.error, ValueError):
                continue
            if not records or records[0][1] != z + 12:
                continue
            for j, (_, start, end, point, flags, tag) in enumerate(records):
                limit = records[j + 1][1] if j + 1 < len(records) else len(b)
                try:
                    raw = payload(b, end, limit, points, False)
                except (AssertionError, IndexError, struct.error, ValueError):
                    continue
                if not raw:
                    continue
                _, p, ids, name, geom = raw
                if geom is not None and (ids[0], ids[-1]) == (u16(b, point), u16(b, point + 2)):
                    yield s, a, p, points, ids, geom


def possible(g, records):
    _, _, _, _, _, degree, knots, control, mode, _ = g
    if mode == 0xffffffff:
        return
    for stream, part, idx, d, dim, k, xyz, edges, trims in records:
        if d != degree or dim != 3 or len(k) != len(knots) or len(xyz) != 3 * len(control):
            continue
        vertices = [tuple(xyz[p:p + 3]) for p in range(0, len(xyz), 3)]
        for rev, x in ((False, vertices), (True, vertices[::-1])):
            t = [k[0] + k[-1] - h for h in reversed(k)] if rev else k
            err = max(abs(a - b) for a, b in zip(knots, t))
            if err <= KNOT_TOL:
                yield stream, part, idx, rev, err, x


def main(root, maps, reader, out):
    run = BASE / 'EXP307/native_spline_records.js'
    c = Counter()
    rows = []
    poses = []
    for f in inputs(root, maps):
        cases = list(curve_rows(f))
        if not cases:
            continue
        source = native_parts(f, run, reader)
        d = f['sha']
        placement = None
        if d.startswith(CASE):
            s, a, p, points, ids, g = cases[0]
            b = s['data']
            assert b[ROTATION - 1] == 1
            vals = struct.unpack_from('<12d', b, ROTATION)
            matrix = [vals[j:j + 3] for j in range(0, 9, 3)]
            assert matrix == [(1., 0., 0.), (0., 0., 1.), (0., -1., 0.)]
            saved = matmul(matrix, tuple(-x for x in vals[9:12]))
            seed = matmul(matrix, g[7][0])
            options = []
            for i, j, x, rev, error, v in possible(g, source):
                t = tuple(a - b for a, b in zip(v[0], seed))
                options.append((math.dist(t, saved), t, i, j, x))
            dist, t, i, j, idx = min(options)
            placement = (matrix, saved, t)
            poses.append([d[:8], s['id'], a, ROTATION, p, idx, saved, t, dist])
        for s, a, p, points, ids, g in cases:
            c['splines'] += 1
            bare = [x for n in source for x in match(g, n)]
            c['unplacedMatches'] += bool(bare)
            c['unplacedExactRecords'] += sum(x[4] == x[5] == x[6] == 0 for x in bare)
            c['unplacedTrimEndMatches'] += sum(length <= KNOT_TOL and pos <= METRES
                                               for x in bare for _, length, pos in x[9])
            framed = []
            if placement:
                matrix, saved, trans = placement
                point_list = [matmul(matrix, point) for point in g[7]]
                pred = [tuple(a + b for a, b in zip(point, trans)) for point in point_list]
                control = [tuple(a + b for a, b in zip(point, saved)) for point in point_list]
                for i, j, x, rev, knot_error, v in possible(g, source):
                    err = max(math.dist(t, q) for t, q in zip(v, pred))
                    if err <= METRES:
                        wrong = max(math.dist(t, q) for t, q in zip(v, control))
                        framed.append([i, j, x, rev, err, knot_error, wrong])
                c['placedMatches'] += bool(framed)
                c['controlPointsPlaced'] += len(pred)
                if framed:
                    c['exactPlacedMatches'] += any(x[4] == x[5] == 0 for x in framed)
                    c['savedOriginOnlyRejected'] += all(x[6] > METRES for x in framed)
                b = s['data']
                K, P, mode, V = g[6:10]
                if 0 < mode < 0xffffffff and len(V) == len(ids):
                    for t, j in zip(V, ids):
                        x = evaluate(K, P, g[5], t)
                        xyz = (*struct.unpack_from('<2d', b, points[j][3] + 2), 0.)
                        c['fitPointComparisons'] += 1
                        c['fitPointMatches'] += math.dist(x, xyz) <= METRES
            rows.append([d, s['id'], a, p, len(g[7]), sorted(bare), sorted(framed)])
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=c, placements=poses, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
