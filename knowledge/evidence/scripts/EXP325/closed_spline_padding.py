"""EXP-325. Compare the closed spline's repeated tail with native controls."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 187, 307, 322)]
from arrays import inputs
from splines import evaluate
from spline_native_checks import native_parts
from compare_native_splines import geometry

METRES = 1e-9


def homogeneous(pts, weights):
    return [tuple(q * w for q in p) + (w,) for p, w in zip(pts, weights)]


def cartesian(row):
    return tuple(v / row[3] for v in row[:3])


def main(root, maps, bounds, reader, dest):
    wanted = {}
    for d, i, _, _, p, n, *_ in json.loads(gzip.decompress(bounds.read_bytes())):
        if d.startswith('15567d51') and n:
            wanted.setdefault((d, i), []).append((p, n))
    runner = BASE / 'EXP307/native_spline_records.js'
    saved = []
    c = Counter()
    max_control = 0.
    max_curve = 0.
    for f in inputs(root, maps):
        d = f['sha']
        sources = [s for s in f['streams'] if (d, s['id']) in wanted]
        if not sources:
            continue
        r = native_parts(f, runner, reader)
        for s in sources:
            for at, nk in sorted(wanted.pop((d, s['id']))):
                _, _, _, _, _, degree, k, pts, mode, weights = geometry(s['data'], at, nk)
                c['savedArrays'] += 1
                assert degree == 3 and mode == 0xffffffff and len(pts) == 2299
                assert pts[-3:] == pts[:3] and weights[-3:] == weights[:3]
                assert k[-3] == k[-2] == k[-1] and k[-3] > k[-degree - 1]
                c['readRepeatedControls'] += 1
                t0, t1 = k[degree], k[-degree - 1]
                work = sorted({x for x in k if t0 <= x <= t1})
                parameters = sorted(set(work) | {(u + v) / 2 for u, v in zip(work, work[1:])})
                source = homogeneous(pts, weights)
                sampled = [cartesian(evaluate(k, source, degree, u)) for u in parameters]
                hits = []
                for stream, part, idx, native_degree, dim, native_k, controls, _, _ in r:
                    if native_degree != degree or dim != 4 or len(controls) != (len(pts) - 2) * dim:
                        continue
                    if tuple(native_k) != k[:-2] or (native_k[degree], native_k[-degree - 1]) != (t0, t1):
                        continue
                    target = [controls[j:j + 4] for j in range(0, len(controls), 4)]
                    if any(q[3] != w for q, w in zip(target, weights)):
                        continue
                    coords = [cartesian(q) for q in target]
                    if math.dist(coords[0], pts[0]) <= METRES:
                        def pose(q):
                            return q
                        form = 'storedFrame'
                    else:
                        h = coords[0][1]
                        def pose(q):
                            return q[0], h + q[2], -q[1]
                        form = 'normalPlacement'
                    err = max(math.dist(pose(x), y) for x, y in zip(pts, coords))
                    if err > METRES:
                        continue
                    c['nativeRecordPairs'] += 1
                    c[form] += 1
                    c['controlChecks'] += len(coords)
                    c['dropFirstTwoRejected'] += max(math.dist(pose(x), y)
                                                     for x, y in zip(pts[2:], coords)) > METRES
                    error = max(math.dist(pose(v), cartesian(evaluate(native_k, target, degree, u)))
                                for u, v in zip(parameters, sampled))
                    max_control = max(max_control, err)
                    max_curve = max(max_curve, error)
                    c['curveSamples'] += len(parameters)
                    c['curveRecordPairsWithinTolerance'] += error <= METRES
                    assert error <= METRES
                    hits.append([stream, part, idx, form, err, len(parameters), error])
                c['arraysWithNativeMatch'] += bool(hits)
                saved.append([d, s['id'], f['version'], at, degree, len(pts), len(k), t0, t1, hits])
    assert not wanted
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=c, maxControlErrorMetres=max_control,
                          maxCurveErrorMetres=max_curve, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
