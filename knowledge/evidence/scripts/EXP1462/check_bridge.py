"""Bound distances to the two supports along each terminal bridge."""
import argparse
import json
from pathlib import Path
import struct

import mpmath as mp


def exact(hex_word):
    x = struct.unpack('<d', bytes.fromhex(hex_word))[0]
    n, d = x.as_integer_ratio()
    return mp.iv.mpf(n) / d


def vec(words):
    return [exact(x) for x in words]


def add(a, b):
    return [x + y for x, y in zip(a, b)]


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def scale(a, s):
    return [x * s for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return mp.iv.sqrt(sum(x ** 2 for x in a))


def radial(a, o, axis):
    v = sub(a, o)
    z = dot(v, axis)
    return norm(sub(v, scale(axis, z))), z


def abs_max(a, b):
    return max(abs(a).b, abs(b).b)


def ceiling_zm(x):
    # The bound is represented by an exact dyadic. Round its rational upward
    # to the next integer zeptometre without a nearest-rounding conversion.
    sign, mantissa, exponent, _ = x._mpi_[1]
    assert not sign
    n = mantissa * 10**21
    if exponent >= 0:
        return n << exponent
    d = 1 << -exponent
    return (n + d - 1) // d


def floor_zm(x):
    sign, mantissa, exponent, _ = x._mpi_[0]
    assert not sign
    n = mantissa * 10**21
    return n << exponent if exponent >= 0 else n // (1 << -exponent)


def bound(s, a, b, length):
    p = scale(add(a, b), mp.iv.mpf('0.5'))
    o, axis = vec(s['p']), vec(s['a'])
    axis = scale(axis, 1 / norm(axis))
    r = exact(s['r'])
    rho, z = radial(p, o, axis)
    lo_rho = (rho - length / 2).a
    assert lo_rho > 0
    hessian = (1 / lo_rho).b

    if s['type'] == 'TORUS':
        major = exact(s['R'])
        w = mp.iv.sqrt((rho - major) ** 2 + z ** 2)
        lo_w = (w - length / 2).a
        assert lo_w > 0
        hessian = max(hessian, (1 / lo_w).b)

        def residual(q):
            v, h = radial(q, o, axis)
            return mp.iv.sqrt((v - major) ** 2 + h ** 2) - r
    else:
        assert s['type'] == 'CYLINDER'

        def residual(q):
            return radial(q, o, axis)[0] - r

    native = abs(residual(b))
    end = abs_max(residual(a), residual(b))
    sag = (hessian * length ** 2 / 8).b
    top = (end + sag).b
    return top, [ceiling_zm(x) for x in [native, end, sag, top]]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('stored', type=Path)
    args.add_argument('bridges', type=Path)
    args.add_argument('--digits', type=int, default=90)
    opts = args.parse_args()
    mp.iv.dps = opts.digits
    stored = {}
    for line in opts.stored.read_text().splitlines():
        row = json.loads(line)
        key = row['h'], row['edge']
        assert key not in stored
        stored[key] = row
    rows = []
    for part in json.loads(opts.bridges.read_text())['parts']:
        for row in part['rows']:
            key = part['h'], row['edge']
            q = stored[key]
            raw = q['stored']
            assert q['curve'] == row['curve'] and row['uniqueOwner']
            assert [raw['start'][0], raw['end'][0]] == (['T', 'L'] if row['reverse'] else ['L', 'T'])
            vertices = [x[0] for x in raw['vertices']]
            if not raw['edgeSense']:
                vertices.reverse()
            if row['reverse']:
                vertices.reverse()
            assert list(map(exact, row['vertex'])) == list(map(exact, vertices[1]))
            a, b = vec(row['last']), vec(row['vertex'])
            length = norm(sub(a, b))
            tol = exact(row['resolution'])
            assert tol > 0
            results = [bound(s, a, b, length) for s in raw['supports']]
            assert all(top < tol for top, _ in results)
            rows.append([*key, part['group'], part['code'], ceiling_zm(length), floor_zm(tol),
                         [x for _, x in results]])
    assert len(rows) == 70
    rows.sort()
    print(json.dumps({'unit': '1e-21 m', 'rows': rows}, separators=(',', ':')))


if __name__ == '__main__':
    main()
