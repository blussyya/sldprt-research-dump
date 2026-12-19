"""Test the rotated mass record without selecting it by tensor agreement."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import struct
import sys

B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B / 'EXP183'))
from arrays import inputs

I = tuple(1.0 if i % 4 == 0 else 0.0 for i in range(9))
ORTHOGONAL = 1e-10
TENSOR = 1e-12


def matrix(a):
    return tuple(a[i:i+3] for i in range(0, 9, 3))


def transpose(a):
    return list(zip(*a, strict=True))


def mult(a, b):
    return [[sum(x*y for x, y in zip(v, w)) for w in transpose(b)] for v in a]


def max_err(a, b):
    return max(abs(x-y) for v, w in zip(a, b) for x, y in zip(v, w))


def orth_err(q):
    return max_err(mult(q, transpose(q)), matrix(I))


def det(q):
    (a, b, c), (d, e, f), (g, h, i) = q
    return a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g)


def main(root, maps, source):
    wanted = defaultdict(list)
    for row in json.loads(gzip.decompress(source.read_bytes())):
        wanted[row[0], row[1]].append(row)
    counts = Counter()
    rows = []
    for f in inputs(root, maps):
        digest = f['sha']
        for s in f['streams']:
            i, b = s['id'], s['data']
            for _, _, code, cfg, order, _, _, _, a, _ in wanted.get((digest, i), ()):
                counts['appearanceRows'] += 1
                C = []
                config = [p for p in f['streams'] if p['type'] == 'Config-N' and
                          p['name'].rsplit('/', 1)[-1] == 'Config-'+str(cfg)]
                for p in range(a+119, min(a+185, len(b)-248)+1):
                    X = struct.unpack_from('<9d', b, p+176)
                    if not all(math.isfinite(x) and abs(x) < 1.000000001 for x in X):
                        continue
                    if orth_err(matrix(X)) > ORTHOGONAL:
                        continue
                    m = struct.unpack_from('<12d', b, p)
                    if not all(math.isfinite(x) for x in m) or min(m[3:6]) <= 0:
                        continue
                    C.append((p, X))
                if len(C) != 1:
                    counts['noUniqueCore'] += 1
                    continue
                (p, X), = C
                counts['identity' if X == I else 'rotated'] += 1
                if X == I:
                    continue
                q = matrix(X)
                u, v, w, xy, xz, yz = struct.unpack_from('<6d', b, p+48)
                raw = ((u, xy, xz), (xy, v, yz), (xz, yz, w))
                J, K, L = struct.unpack_from('<3d', b, p+152)
                target = ((J, 0, 0), (0, K, 0), (0, 0, L))
                scale = max(abs(x) for r in raw for x in r)
                assert scale > 0 and 0 < J <= K <= L

                def error(m, n):
                    return max_err(mult(mult(m, raw), transpose(m)), n)/scale

                shifted = []
                for shift in (-4, -2, 2, 4):
                    vals = struct.unpack_from('<12d', b, p+152+shift)
                    D = ((vals[0], 0, 0), (0, vals[1], 0), (0, 0, vals[2]))
                    Y = matrix(vals[3:])
                    shifted.append(all(math.isfinite(x) and abs(x) < 1.000000001 for x in vals[3:])
                                   and orth_err(Y) <= ORTHOGONAL and error(Y, D) <= TENSOR)
                rel = error(q, target)
                wrong = error(transpose(q), target)
                negated = [[x if j == k else -x for k, x in enumerate(r)] for j, r in enumerate(raw)]
                sign_err = max_err(mult(mult(q, negated), transpose(q)), target)/scale
                identity = max_err(raw, target)/scale
                assert rel <= TENSOR < min(wrong, sign_err, identity)
                assert abs(det(q)-1.0) <= ORTHOGONAL and not any(shifted)
                dup = bool(config and b[p:p+248] in config[0]['data'])
                rows.append(dict(file=digest, stream=i, code=code, config=cfg, at=p, order=order,
                                 end=p+248, orthogonalError=orth_err(q), determinantError=abs(det(q)-1.0),
                                 rotatedRelative=rel, transposedRelative=wrong, signControlRelative=sign_err,
                                 identityRelative=identity, shifted=shifted, exactCopy=dup))
    print(json.dumps(dict(counts=counts, rows=rows), sort_keys=True, indent=1))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
