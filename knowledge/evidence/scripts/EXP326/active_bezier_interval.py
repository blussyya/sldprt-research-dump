"""EXP-326. Check the active interval inside three longer Bezier domains."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 187, 307, 322)]
from arrays import arrays, inputs
from splines import evaluate
from spline_native_checks import native_parts
from compare_native_splines import geometry

METRES = 1e-9
CASES = {('06b5063b', 8, 79438), ('06b5063b', 8, 81452), ('2f121983', 9, 345137)}


def split(points, t):
    left, right = [points[0]], [points[-1]]
    while len(points) > 1:
        points = [tuple((1 - t) * a + t * b for a, b in zip(x, y))
                  for x, y in zip(points, points[1:])]
        left.append(points[0])
        right.append(points[-1])
    return left, right[::-1]


def main(root, maps, reader, dest):
    handles = defaultdict(list)
    source_ranges = BASE / 'EXP187/ranges.json.gz'
    for d, stream, a, kind, _, _, end, *tail in json.loads(gzip.decompress(source_ranges.read_bytes())):
        if kind == 'handles' and (d, stream, end + 86) in CASES:
            handles[d, stream].append((a, end + 86, tail[0][0], tail[0][-1]))
    runner = BASE / 'EXP307/native_spline_records.js'
    saved = []
    c = Counter()
    maximum = 0., 0.
    for f in inputs(root, maps):
        d = f['sha']
        sources = [s for s in f['streams'] if (d[:8], s['id']) in handles]
        if not sources:
            continue
        native = native_parts(f, runner, reader)
        for s in sources:
            b = s['data']
            slots = {a: pts for a, _, pts, *_ in arrays(b, f['version'])}
            for a, p, first, end in sorted(handles.pop((d[:8], s['id']))):
                code = f['version']
                n, = struct.unpack_from('<I', b, p)
                g = geometry(b, p, n)
                deg, k, control, mode, _ = g[5:]
                assert mode == 0 and len(control) == deg + 1
                assert k[:deg + 1] == (k[0],) * (deg + 1)
                assert k[deg + 1:] == (k[-1],) * (deg + 1)
                lo, hi = k[0], k[-1]
                assert lo < 0 < 1 < hi
                xyz = [(*struct.unpack_from('<2d', b, slots[a][idx][3] + 2), 0.)
                       for idx in (first, end)]
                c['arrays'] += 1
                endpoint_error = max(math.dist(p, evaluate(k, control, deg, u))
                                     for p, u in zip(xyz, (0., 1.)))
                full_error = max(math.dist(p, evaluate(k, control, deg, u))
                                 for p, u in zip(xyz, (lo, hi)))
                c['endpointsMatchUnitInterval'] += endpoint_error <= METRES
                c['fullDomainEndpointRejected'] += full_error > METRES
                ta, tb = -lo / (hi - lo), (1 - lo) / (hi - lo)
                right = split(control, ta)[1]
                clipped = split(right, (tb - ta) / (1 - ta))[0]
                hits = []
                for st, part, idx, d2, dim, nk, values, _, _ in native:
                    if d2 != deg or dim != 3 or len(values) != 3 * len(clipped):
                        continue
                    if nk != [0] * (deg + 1) + [1] * (deg + 1):
                        continue
                    cp = [tuple(values[q:q + 3]) for q in range(0, len(values), 3)]
                    err = max(math.dist(x, y) for x, y in zip(clipped, cp))
                    if err > METRES:
                        continue
                    c['nativePairsWithoutFitting'] += 1
                    params = [j / 256. for j in range(257)]
                    diff = max(math.dist(evaluate(k, control, deg, t), evaluate(nk, cp, deg, t))
                               for t in params)
                    assert diff <= METRES
                    c['curveSamples'] += len(params)
                    maximum = max(maximum[0], err), max(maximum[1], diff)
                    hits.append([st, part, idx, err, diff])
                c['arraysWithNativeMatch'] += bool(hits)
                saved.append([d, s['id'], code, a, p, deg, lo, hi, first, end,
                              endpoint_error, full_error, sorted(hits)])
    assert not handles and len(saved) == len(CASES)
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=c, maxControlErrorMetres=maximum[0], maxCurveErrorMetres=maximum[1],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
