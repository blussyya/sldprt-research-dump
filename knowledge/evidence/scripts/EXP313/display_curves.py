"""EXP-313. Check display arc fields, point triples, and polyline counts."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 299)]
from feature_nodes import inputs
from display_vectors import styles


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return math.sqrt(dot(a, a))


def points(b, a, n):
    return [tuple(p) for p in struct.iter_unpack('<3d', b[a:a + 24 * n])]


def plausible(p):
    return all(math.isfinite(v) and abs(v) < 1e4 for point in p for v in point)


def main(root, maps, dest):
    saved = []
    counts = defaultdict(Counter)
    maxima = [0] * 5
    arc_tails, tri_flags, path_sizes = Counter(), Counter(), Counter()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        for s in f['streams']:
            if s['type'] != 'DisplayLists':
                continue
            b = s['data']
            es = list(styles(b))
            starts = {p for p, _, _, _ in es}
            line_points, arc_points = set(), set()
            for _, _, z, _ in es:
                kind = struct.unpack_from('<2I', b, z)
                if kind == (80, 4) and z + 57 <= len(b):
                    line_points.update(points(b, z + 8, 2))
                if kind == (128, 2) and z + 108 <= len(b):
                    arc_points.update(points(b, z + 8, 2))
            for header, _, z, _ in es:
                a = z + 8
                size, kind = struct.unpack_from('<2I', b, z)
                tail = []
                if (size, kind) == (128, 2):
                    c['arcHeaders'] += 1
                    end = a + 100
                    if end > len(b):
                        continue
                    p = points(b, a, 4)
                    if not plausible(p):
                        continue
                    start, finish, origin, axis = p
                    v1, v2 = sub(start, origin), sub(finish, origin)
                    r1, r2 = norm(v1), norm(v2)
                    h1, h2 = dot(v1, axis), dot(v2, axis)
                    errs = [abs(r1 - r2), abs(1 - norm(axis)),
                            abs(h1 - h2), abs(h1), abs(h2)]
                    maxima = [max(m, v) for m, v in zip(maxima, errs)]
                    if not r1 or max(errs[:3]) >= 1e-8:
                        continue
                    c['arcs'] += 1
                    c['arcRepeatedEnds'] += start == finish
                    c['arcEndsOnOtherLines'] += (start in line_points) + (finish in line_points)
                    c['arcOriginOnPlane'] += max(errs[3:]) < 1e-8
                    c['arcFollowingPoint'] += b[end:end + 8] == struct.pack('<2I', 56, 1)
                    if end + 32 <= len(b) and b[end:end + 8] == struct.pack('<2I', 56, 1):
                        c['arcExactOriginInPoint'] += b[end + 8:end + 32] == b[a + 48:a + 72]
                    arc_tails[struct.unpack_from('<I', b, a + 96)[0]] += 1
                    form = 'arc'
                elif (size, kind) == (120, 6):
                    c['tripleHeaders'] += 1
                    end = a + 80
                    if end > len(b) or struct.unpack_from('<I', b, a + 4)[0] != 3:
                        continue
                    p = points(b, a + 8, 3)
                    if not plausible(p):
                        continue
                    v1, v2 = sub(p[1], p[0]), sub(p[2], p[0])
                    if dot(v1, v1) * dot(v2, v2) - dot(v1, v2) ** 2 <= 1e-20:
                        continue
                    c['triples'] += 1
                    c['tripleConstantAxis'] += any(max(t[i] for t in p) - min(t[i] for t in p) < 1e-8
                                                    for i in range(3))
                    c['triplePointsOnLines'] += sum(t in line_points for t in p)
                    c['triplePointsOnArcs'] += sum(t in arc_points for t in p)
                    tri_flags[struct.unpack_from('<I', b, a)[0]] += 1
                    form = 'triple'
                elif kind == 5:
                    c['pathHeaders'] += 1
                    n, rem = divmod(size - 48, 24)
                    end = a + 8 + 24 * n
                    if rem or n < 2 or n > 10000 or end > len(b):
                        continue
                    if struct.unpack_from('<I', b, a)[0] != n:
                        continue
                    p = points(b, a + 4, n)
                    if not plausible(p) or b[end - 4:end] != bytes(4):
                        continue
                    c['paths'] += 1
                    c['pathPoints'] += n
                    c['pathEndsOnLines'] += (p[0] in line_points) + (p[-1] in line_points)
                    path_sizes[n] += 1
                    tail = [n]
                    form = 'path'
                else:
                    continue
                c[form + 'Bytes'] += end - header
                c[form + 'NextStyle'] += end in starts
                c[form + 'ShiftedStyle'] += (end - 1 in starts) + (end + 1 in starts)
                saved.append([d, s['id'], code, header, z, end, form, *tail])
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(saved), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, arcChecksMax=maxima, arcTailWords=arc_tails,
                          tripleFlags=tri_flags, pathPointCounts=path_sizes,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
