"""EXP-324. Check matching spline placements using saved rotations and translations."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 187, 307, 322)]
from arrays import inputs
from spline_native_checks import native_parts
from compare_native_splines import dot, geometry, sub

METRES = 1e-9
KNOTS = 1e-12


def poses(b):
    for m in re.finditer(re.escape(struct.pack('<d', 1)), b):
        p = m.start() - 96
        if p < 1 or b[p - 1] != 1:
            continue
        v = struct.unpack_from('<12d', b, p)
        matrix = tuple(v[j:j + 3] for j in (0, 3, 6))
        offset = v[9:]
        if not all(math.isfinite(x) and abs(x) <= 1.00000001 for x in v[:9]):
            continue
        if not all(math.isfinite(x) and abs(x) <= 100 for x in offset):
            continue
        if max(abs(dot(matrix[i], matrix[j]) - int(i == j))
               for i in range(3) for j in range(3)) > 1e-12:
            continue
        yield p, matrix, offset


def variants(matrix, offset, pts):
    transposed = tuple(tuple(matrix[i][j] for i in range(3)) for j in range(3))
    correct = [tuple(dot(row, sub(p, offset)) for row in matrix) for p in pts]
    plus = [tuple(dot(row, p) + t for row, t in zip(matrix, offset)) for p in pts]
    wrong_r = [tuple(dot(row, sub(p, offset)) for row in transposed) for p in pts]
    return correct, plus, wrong_r


def main(root, maps, bounds, reader, dest):
    wanted = defaultdict(list)
    for d, i, code, _, p, n, *_ in json.loads(gzip.decompress(bounds.read_bytes())):
        if code == 15000 and n:
            wanted[d, i].append((p, n))
    runner = BASE / 'EXP307/native_spline_records.js'
    counts = Counter()
    data, frames = [], []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        sources = [s for s in f['streams'] if (d, s['id']) in wanted]
        if not sources:
            continue
        records = native_parts(f, runner, reader)
        for s in sources:
            rows = sorted(wanted.pop((d, s['id'])))
            b = s['data']
            saved = list(poses(b))
            c = Counter(arrays=len(rows), candidateFrames=len(saved))
            used = defaultdict(int)
            for p, n in rows:
                g = geometry(b, p, n)
                degree, k, pts, mode, _ = g[5:]
                assert mode != 0xffffffff
                placements = {a: variants(r, t, pts) for a, r, t in saved}
                results = []
                controls = [False, False]
                for st, part, j, d2, dim, k2, vals, _, _ in records:
                    if d2 != degree or dim != 3 or len(vals) != 3 * len(pts) or len(k2) != len(k):
                        continue
                    native = [tuple(vals[i:i + 3]) for i in range(0, len(vals), 3)]
                    for rev in (False, True):
                        t2 = [k2[0] + k2[-1] - x for x in reversed(k2)] if rev else k2
                        if max(abs(a - z) for a, z in zip(k, t2)) > KNOTS:
                            continue
                        target = native[::-1] if rev else native
                        for a, xyz in placements.items():
                            errors = [max(math.dist(v, w) for v, w in zip(target, pp)) for pp in xyz]
                            controls[0] |= errors[1] <= METRES
                            controls[1] |= errors[2] <= METRES
                            if errors[0] <= METRES:
                                results.append([a, st, part, j, rev, errors[0]])
                c['savedFrameMatches'] += bool(results)
                c['plusTranslationMatches'] += controls[0]
                c['transposedRotationMatches'] += controls[1]
                for a in {r[0] for r in results}:
                    used[a] += 1
                data.append([d, s['id'], code, p, sorted(results)])
            c['winningFrameOffsets'] = len(used)
            c['winningDistinctFrames'] = len({(r, t) for a, r, t in saved if a in used})
            counts.update(c)
            frames.append([d[:8], s['id'], c, sorted(used.items())])
    assert not wanted
    raw = json.dumps(sorted(data), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=counts, byStream=frames, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
