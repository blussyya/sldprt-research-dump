"""EXP-382. Compare stored tangent axes with vertex normals and UV steps."""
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
sys.path.insert(0, str(BASE / 'EXP381'))
from expanded_display_arrays import arr, floats, inputs


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return tuple(a[(j + 1) % 3] * b[(j + 2) % 3] - a[(j + 2) % 3] * b[(j + 1) % 3]
                 for j in range(3))


def geometry(b, a, z, fields, c):
    x, strips = arr(b, a, z, 4, 8)
    stop, n = arr(b, x, z, 12, 100)
    norm_end, m = arr(b, stop, z, 12, 100)
    pts = floats(b, x + 16, stop, 3)
    normals = floats(b, stop + 16, norm_end, 3)
    p, u, q, r, _, pairs, first, second, _ = fields
    assert n == m == pairs == first == second
    uv = floats(b, p + 16, u, 2)
    tangents = floats(b, u + 20, q, 3)
    bitangents = floats(b, q + 16, r, 3)
    maximum = 0.0
    for k, (normal, t, s) in enumerate(zip(normals, tangents, bitangents)):
        c['frameRows'] += 1
        n0, nt, ns = map(lambda x: math.hypot(*x), (normal, t, s))
        assert min(n0, nt, ns) > 1e-12
        error = max(abs(dot(normal, t) / (n0 * nt)), abs(dot(normal, s) / (n0 * ns)),
                    abs(dot(t, s) / (nt * ns)))
        maximum = max(maximum, error)
        c['orthogonalAt1e-5'] += error < 1e-5
        c['orthogonalAt1e-6'] += error < 1e-6
        h = dot(cross(t, s), normal) / (n0 * nt * ns)
        c['positiveHandedness'] += abs(1 - h) < 1e-6
        c['negativeHandedness'] += abs(-1 - h) < 1e-6
        # Many planes have a constant frame, so the next-slot control can also agree.
        alt = tangents[(k + 1) % n]
        d = math.hypot(*alt)
        c['shiftedNormalTangentOrthogonalAt1e-6'] += bool(d) and abs(dot(normal, alt) / (n0 * d)) < 1e-6
    i0 = 0
    for count in struct.unpack_from(f'<{strips}I', b, a + 16):
        for i in range(i0, i0 + count - 1):
            uu, vv = (y - x for x, y in zip(uv[i], uv[i + 1]))
            dp = tuple(y - x for x, y in zip(pts[i], pts[i + 1]))
            d = math.hypot(*dp)
            nt, ns = math.hypot(*tangents[i]), math.hypot(*bitangents[i])
            if min(d, nt, ns) < 1e-12:
                continue
            t_dot, s_dot = dot(dp, tangents[i]) / (d * nt), dot(dp, bitangents[i]) / (d * ns)
            if abs(uu) > 1e-6 and abs(vv) < 1e-7:
                c['stepOnlyU'] += 1
                c['firstAgreesU'] += t_dot * uu > 0 and abs(t_dot) > 0.9
                c['secondAgreesU'] += s_dot * uu > 0 and abs(s_dot) > 0.9
            elif abs(vv) > 1e-6 and abs(uu) < 1e-7:
                c['stepOnlyV'] += 1
                c['secondAgreesV'] += s_dot * vv > 0 and abs(s_dot) > 0.9
                c['firstAgreesV'] += t_dot * vv > 0 and abs(t_dot) > 0.9
        i0 += count
    assert i0 == n
    return maximum


def main(fixtures, maps, bounded, out):
    raw = json.loads(gzip.decompress(bounded.read_bytes()))
    wanted = {(d, i, j, z): fields for d, i, j, code, z, _, fields in raw if code == 7000}
    by_file = defaultdict(Counter)
    spans = []
    max_error = 0.0
    for f in inputs(fixtures, maps):
        if f['version'] != 7000:
            continue
        d = f['sha']
        for s in f['streams']:
            if s['type'] != 'DisplayLists__ZLB':
                continue
            for j, part in enumerate(s['parts']):
                raw = s['data']
                b = b''.join(zlib.decompress(raw[p + 8:q]) for p, q, *_ in part['chunks'])
                c = by_file[d[:8]]
                for a, z, label, *_ in part['spans']:
                    if label != 'displayGeometry':
                        continue
                    fields = wanted.pop((d, s['id'], j, z))
                    num = Counter()
                    err = geometry(b, a, z, fields, num)
                    max_error = max(max_error, err)
                    num['faces'] = 1
                    c.update(num)
                    spans.append([d, s['id'], j, a, z, num])
    assert not wanted
    raw = json.dumps(sorted(spans), separators=(',', ':'), sort_keys=True).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    total = Counter()
    for c in by_file.values():
        total.update(c)
    print(json.dumps(dict(totals=total, byFile=by_file, maxAbsoluteCosine=max_error,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
