"""EXP-381. Read the auxiliary arrays in inflated display faces."""
import gzip
import hashlib
import json
import math
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP190'))
from prefixes import arr, inputs, u32


def shape(b, p, stop, vertices):
    first = arr(b, p, stop, 8, 100)
    if first is None:
        return
    a, n = first
    if a + 4 > stop or u32(b, a) != 1:
        return
    second = arr(b, a + 4, stop, 12, 100)
    if second is None:
        return
    q, m = second
    third = arr(b, q, stop, 12, 100)
    if third is None:
        return
    r, k = third
    if r + 4 > stop:
        return
    flag = u32(b, r)
    if flag not in (0, 1):
        return
    end = r + 4
    option = []
    if flag:
        for _ in range(2):
            value = arr(b, end, stop, 4, 100)
            if value is None or value[1] != vertices:
                return
            option.append((end, value[0]))
            end = value[0]
    return [p, a, q, r, end, n, m, k, option]


def floats(b, a, z, width):
    return list(struct.iter_unpack('<' + 'f' * width, b[a:z]))


def main(fixtures, maps, out):
    by_code = defaultdict(Counter)
    ranges = []
    for f in inputs(fixtures, maps):
        d, code = f['sha'], f['version']
        c = by_code[code]
        for s in f['streams']:
            if s['type'] != 'DisplayLists__ZLB':
                continue
            raw = s['data']
            for section, part in enumerate(s['parts']):
                b = b''.join(zlib.decompress(raw[p + 8:q]) for p, q, *_ in part['chunks'])
                faces = [(a, z) for a, z, kind, *_ in part['spans'] if kind == 'displayGeometry']
                for (a, z), (stop, _) in zip(faces, faces[1:] + [(len(b), len(b))]):
                    c['faces'] += 1
                    aa = arr(b, a, z, 4, 8)
                    if aa is None:
                        continue
                    x, ns = aa
                    base = arr(b, x, z, 12, 100)
                    if base is None:
                        continue
                    q0, vertices = base
                    saved_xyz = set(floats(b, x + 16, q0, 3))
                    found = [shape(b, z + off, stop, vertices) for off in (132, 140)]
                    checks = [r for r in found if r is not None]
                    if len(checks) != 1:
                        c['ambiguousOrMissing'] += 1
                        continue
                    p, u, q, r, end, n, m, k, extras = checks[0]
                    c['read'] += 1
                    c[f'start{p - z}'] += 1
                    c['bytes'] += end - p
                    c['stripVertices'] += vertices
                    c['stripSumExact'] += sum(struct.unpack_from(f'<{ns}I', b, a + 16)) == vertices
                    c['shiftedStart'] += sum(shape(b, p + shift, stop, vertices) is not None
                                             for shift in (-2, 2))
                    c['sameFirstThreeCounts'] += n == m == k
                    c['f32Pairs'] += n
                    c['firstTripleRows'] += m
                    c['firstTripleExactSavedVertices'] += sum(v in saved_xyz for v in floats(b, u + 20, q, 3))
                    c['secondTripleRows'] += k
                    c['secondTripleUnitLength'] += sum(abs(math.hypot(*v) - 1) <= 1e-6
                                                       for v in floats(b, q + 16, r, 3))
                    c['withVertexArrays'] += bool(extras)
                    c['vertexValuesPerArray'] += vertices if extras else 0
                    for y, e in extras:
                        ff = floats(b, y + 16, e, 1)
                        c['vertexValuesFinite'] += sum(math.isfinite(v[0]) for v in ff)
                        c['vertexValuesUnitInterval'] += sum(0 <= v[0] <= 1 for v in ff)
                    ranges.append([d, s['id'], section, code, z, vertices, checks[0]])
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    total = Counter()
    for c in by_code.values():
        total.update(c)
    print(json.dumps(dict(totals=total, byCode={k: v for k, v in by_code.items() if v},
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
