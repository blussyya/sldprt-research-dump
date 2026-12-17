"""EXP-307. Compare declared spline data with independent native curve records."""
import gzip
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 187)]
from arrays import arrays, inputs
from splines import evaluate, payload

NAME = b'cptsSplineList_c'
MARK = struct.pack('<HHH', 65535, 1, len(NAME)) + NAME
METRES = 1e-9
KNOT_TOL = 1e-12


def ends(geometry):
    _, _, _, _, _, degree, knots, pts, mode, w = geometry
    if mode == 0xffffffff:
        packed = [tuple(c * x for c in p) + (x,) for p, x in zip(pts, w)]
    else:
        packed = pts
    result = [evaluate(knots, packed, degree, u)
              for u in (knots[degree], knots[-degree - 1])]
    if mode == 0xffffffff:
        result = [tuple(c / p[-1] for c in p[:-1]) for p in result]
    return result


def native_parts(f, runner, reader):
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch)
        for s in f['streams']:
            raw = s['data']
            for j, p in enumerate(s['parts']):
                if not p.get('chunks') or p['kind'] in ('deltas', 'opaque', 'display'):
                    continue
                data = b''.join(zlib.decompress(raw[a + 8:z]) for a, z, *_ in p['chunks'])
                if data.startswith(b'PS\0\0'):
                    (path / f"{f['sha']}-{s['id']}-{j}.bin").write_bytes(data)
        return json.loads(subprocess.check_output(['node', str(runner), scratch, str(reader)]))


def match(g, native):
    _, _, _, _, _, degree, K, P, mode, W = g
    i, j, node, deg, dim, T, vals, edges, trims = native
    if degree != deg or len(P) * dim != len(vals) or len(K) != len(T):
        return []
    if T[-1] <= T[0] or K[-1] <= K[0]:
        return []
    if (dim == 4) != (mode == 0xffffffff):
        return []
    X = [vals[k:k + dim] for k in range(0, len(vals), dim)]
    if dim == 4 and any(r[3] <= 0 for r in X):
        return []
    result = []
    for rev, x in ((False, X), (True, X[::-1])):
        U = [T[0] + T[-1] - t for t in reversed(T)] if rev else T
        if dim == 4:
            y = [tuple(v / p[3] for v in p[:3]) for p in x]
            err_w = max(abs(p[3] / x[0][3] - w / W[0]) for p, w in zip(x, W))
        else:
            y, err_w = x, 0.0
        err_p = max(math.dist(p, q) for p, q in zip(y, P))
        err_k = max(abs(u - v) for u, v in zip(U, K))
        if err_p > METRES or err_k > KNOT_TOL or err_w > KNOT_TOL:
            continue
        pu, pv = ends(g)
        link = []
        for edge, a, b in edges:
            if a is not None and b is not None:
                err = min(max(math.dist(a, pu), math.dist(b, pv)),
                          max(math.dist(b, pu), math.dist(a, pv)))
                link.append([edge, err])
        wrong = max(math.dist(p, q) for p, q in zip(reversed(y), P))
        trim = []
        for ref, t0, t1, p, q in trims:
            interval = sorted((t0, t1))
            stop = max(abs(interval[0] - K[0]), abs(interval[1] - K[-1]))
            pos = min(max(math.dist(pu, p), math.dist(pv, q)),
                      max(math.dist(pu, q), math.dist(pv, p)))
            trim.append([ref, stop, pos])
        result.append([i, j, node, rev, err_p, err_k, err_w, wrong, link, trim])
    return result


def main(root, maps, reader, output):
    runner = Path(__file__).resolve().with_name('native_spline_records.js')
    totals = Counter()
    result = []
    for f in inputs(root, maps):
        code, d = f['version'], f['sha']
        cases = []
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            for m in re.finditer(re.escape(MARK), b):
                a = m.start()
                _, p, ids, declared, curve = payload(b, a - 2, len(b), range(65536), False)
                if curve is None:
                    totals['emptyDeclarations'] += 1
                    continue
                cases.append((s, a, ids, curve))
        if not cases:
            continue
        native = native_parts(f, runner, reader)
        for s, a, ids, g in cases:
            totals['declaredCurves'] += 1
            totals['nativeCandidates'] += len(native)
            found = sorted(x for n in native for x in match(g, n))
            pu, pv = ends(g)
            previous = []
            for start, end, points, *_ in arrays(s['data'], code):
                if max(ids[0], ids[-1]) >= len(points):
                    continue
                xyz = [(*struct.unpack_from('<2d', s['data'], r[3] + 2), 0.0) for r in points]
                if max(math.dist(pu, xyz[ids[0]]), math.dist(pv, xyz[ids[-1]])) <= METRES:
                    previous.append(start)
            totals['sketchHandleSlotMatches'] += bool(previous)
            totals['curveMatches'] += bool(found)
            totals['curveMatchesWithoutSketchSlots'] += bool(found) and not previous
            totals['controlPointsCompared'] += len(g[7]) if found else 0
            totals['nativeRecordsMatched'] += len(found)
            totals['wrongOrderControlRejected'] += sum(x[7] > METRES for x in found)
            totals['exactCurveMatches'] += sum(x[4] == x[5] == x[6] == 0 for x in found)
            totals['edgeEndsMatch'] += sum(err <= METRES for x in found for _, err in x[8])
            totals['trimRecords'] += sum(len(x[9]) for x in found)
            totals['trimMatchesBothEnds'] += sum(p <= KNOT_TOL and q <= METRES
                                                for x in found for _, p, q in x[9])
            totals['trimMatchesBasisOnly'] += sum(p > KNOT_TOL or q > METRES
                                                 for x in found for _, p, q in x[9])
            result.append([d, s['id'], code, a, len(g[7]), previous, found])
    raw = json.dumps(sorted(result), separators=(',', ':')).encode()
    output.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=totals, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
