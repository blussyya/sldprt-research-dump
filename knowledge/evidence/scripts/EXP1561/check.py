"""Check trim uniqueness inside the stored open B_CURVE basis."""
import hashlib
import json
from pathlib import Path
import sys
from collections import Counter, defaultdict
from lzma import open as xopen

base = Path(sys.argv[1])
exec(compile(base.read_text().split('P=json.load(sys.stdin)')[0], str(base), 'exec'))

def endpoints_unique(poly):
    return all(x >= 0 for x in poly) and any(x > 0 for x in poly)

def half(poly):
    left, right = [poly[0]], [poly[-1]]
    while len(poly) > 1:
        poly = [(a + b) / 2 for a, b in zip(poly, poly[1:])]
        left.append(poly[0])
        right.append(poly[-1])
    return left, right[::-1]

def in_positive_range(poly, keep_left, keep_right, depth=0):
    if (not keep_left and poly[0] <= 0) or (not keep_right and poly[-1] <= 0):
        return None
    if endpoints_unique(poly):
        return depth
    if depth == 7:
        return None
    a, b = half(poly)
    if a[-1] <= 0:
        return None
    u = in_positive_range(a, keep_left, False, depth + 1)
    v = in_positive_range(b, False, keep_right, depth + 1)
    return None if None in (u, v) else max(u, v)

def increasing(poly, depth=0):
    if poly[0] < 0 or poly[-1] < 0:
        return None
    if endpoints_unique(poly):
        return depth
    if depth == 7:
        return None
    a, b = half(poly)
    u = increasing(a, depth + 1)
    v = increasing(b, depth + 1)
    return None if None in (u, v) else max(u, v)

def difference(xs):
    return [(len(xs) - 1) * (b - a) for a, b in zip(xs, xs[1:])]

def trim_polynomial(P):
    while P and not P[-1]:
        P = P[:-1]
    return P

def bezier_power(P):
    d = len(P) - 1
    return trim_polynomial([comb(d, i) * sum((-1)**(i-j) * comb(i, j) * P[j]
                          for j in range(i+1)) for i in range(d+1)])

def remainder(A, B):
    A = A[:]
    while A and len(A) >= len(B):
        n, v = len(A) - len(B), A[-1] / B[-1]
        A = trim_polynomial(A[:n] + [a - v*b for a,b in zip(A[n:], B)])
    return A

def gcd(A, B):
    while B:
        A, B = B, remainder(A, B)
    return [] if not A else [a / A[-1] for a in A]

def divide_by_u_minus_1(P):
    Q = [F(0)] * (len(P)-1)
    Q[-1] = P[-1]
    for i in range(len(Q)-2, -1, -1):
        Q[i] = P[i+1] + Q[i+1]
    assert P[0] + Q[0] == 0
    return Q

def sign_changes(P):
    T = [1 if x > 0 else -1 for x in P if x]
    return sum(a != b for a,b in zip(T,T[1:]))

def closed_root_counts(P):
    if not P:
        return None
    start, end = not P[0], not sum(P)
    if start:
        while P and not P[0]:
            P = P[1:]
    if end:
        while not sum(P):
            P = divide_by_u_minus_1(P)
    if len(P) == 1:
        return start, end, 0
    D = [i*P[i] for i in range(1, len(P))]
    sturm = [P, D]
    while A := remainder(sturm[-2], sturm[-1]):
        sturm.append([-x for x in A])
    roots = sign_changes([p[0] for p in sturm]) - sign_changes([sum(p) for p in sturm])
    assert 0 <= roots <= len(P)-1
    return start, end, roots

def endpoint_zeros(span, target):
    out = []
    for P in span:
        w = [p[3] for p in P]
        power = [bezier_power(sub([q[i] for q in P], sc(w, z))) for i,z in enumerate(target)]
        out.append(closed_root_counts(gcd(gcd(power[0],power[1]),power[2])))
    return out

def intervals(p):
    c = p['c']
    assert p['params'] is None and not c['periodic'] and not c['closed']
    n, d, j = c['nc'], c['degree'], c['dim']
    K = [F(u) for u, m in zip(c['knots'], c['mult']) for _ in range(m)]
    C = [vr(c['xyz'][k:k+j]) for k in range(0, n * j, j)]
    if j == 3:
        C = [v + [F(1)] for v in C]
    span = [bezier(K[k], K[k + 1], k, d, K, C)
            for k in range(d, n) if K[k] < K[k + 1]]
    return span

def spans_positive(poly, predicate):
    return [predicate(p, i) for i, p in enumerate(poly)]

def run(p, prev):
    span = intervals(p)
    assert len(span) == prev['spanCount']
    assert all(q[3] > 0 for P in span for q in P)
    assert all(project(a[-1]) == project(b[0]) for a, b in zip(span, span[1:]))
    left, right = project(span[0][0]), project(span[-1][-1])
    d = sub(right, left)
    ordered = [left, right] if p['sense'] else [right, left]
    assert ordered == list(map(vr, p['vr']))
    assert all(support(P, f) is True for P in span for f in p['fs']
               if f['face'] in {q['face'] for q in prev['finiteIdentitySupports'] if q.get('exact')})
    r = {k: prev[k] for k in ('h', 'group', 'code', 'config', 'edge', 'basis', 'inputDigest', 'degree', 'rational', 'topology', 'spanCount', 'decodedEdgeSense')}
    r['sameEndpointPositions'] = not any(d)
    if not any(d) or p['topology'] != 'two distinct vertices':
        return r
    assert ordered != list(reversed(list(map(vr, p['vr']))))
    d2 = dot(d, d)
    ww = [[q[3] for q in P] for P in span]
    nn = [[dot(d, sub(q[:3], sc(left, q[3]))) for q in P] for P in span]
    nn_hi = [sub(sc(w, d2), n) for w, n in zip(ww, nn)]
    m = len(span)
    a = spans_positive(nn, lambda poly, i: in_positive_range(poly, i == 0, False))
    b = spans_positive(nn_hi, lambda poly, i: in_positive_range(poly, False, i == m - 1))
    dn = [sub(product(difference(n), w), product(n, difference(w))) for n, w in zip(nn, ww)]
    signs = list(map(increasing, dn))
    r['strictProjection'] = None not in signs
    r['endpointsUnique'] = None not in a and None not in b
    r['endpointsDepth'] = None if not r['endpointsUnique'] else max(a+b)
    r['projectionDepth'] = None if not r['strictProjection'] else max(signs)
    r['refusedEndpointIntervals'] = sum(v is None for v in a) + sum(v is None for v in b)
    if not r['endpointsUnique'] and not r['strictProjection']:
        lz, rz = endpoint_zeros(span, left), endpoint_zeros(span, right)
        r['commonLeftZeros'] = lz
        r['commonRightZeros'] = rz
        r['uniqueByCommonRoots'] = (
            lz[0] == (True, False, 0) and rz[-1] == (False, True, 0) and
            all(q == (False, False, 0) for q in lz[1:] + rz[:-1]))
    return r

# Rational sample polynomials for repeat, violation and strict-sign controls.
assert in_positive_range(list(map(F, (0, 1, 2, 3))), True, False) == 0
assert in_positive_range(list(map(F, (0, 0, 0))), True, True) is None
assert in_positive_range(list(map(F, (0, -1, 1))), True, False) is None
assert increasing(list(map(F, (1, 0, 1)))) == 0
assert increasing(list(map(F, (1, -3, 1)))) is None
assert in_positive_range(list(map(F, (0, 2, -1, 1))), True, False) == 1
assert in_positive_range(list(map(F, (1, -1, 2, 0))), False, True) == 1
assert increasing(difference(list(map(F, (0, 2, -1, 1))))) is None

assert closed_root_counts(list(map(F, (0, 0, 4, -8, 4)))) == (True, True, 0)
assert closed_root_counts(list(map(F, (1, -6, 6)))) == (False, False, 2)
assert closed_root_counts(list(map(F, (1, -4, 4)))) == (False, False, 1)
assert closed_root_counts([]) is None
assert gcd(list(map(F, (-1, 2))), list(map(F, (1, -4, 4)))) == [F(-1, 2), F(1)]
assert gcd(list(map(F, (1, 0, 1))), list(map(F, (1, 0, 2)))) == [F(1)]

with xopen(sys.argv[2], 'rt') as f:
    proof = json.load(f)
select = { (q['h'], q['edge']): q for q in proof
           if q.get('completeUnguardedDomainAtVertices') and
           any(x.get('exact') and x['type'] == 'PLANE' for x in q['finiteIdentitySupports']) }
assert len(select) == 503
result = []
for p in json.load(sys.stdin):
    q = select.pop((p['h'],p['edge']), None)
    if q is not None:
        c = p['c']
        digest = hashlib.sha256(json.dumps([c['degree'],c['dim'],c['rat'],c['xyz'],c['knots'],c['mult'],p['params']],separators=(',',':')).encode()).hexdigest()
        assert digest == q['inputDigest']
        result.append(run(p, q))
assert not select
by_group = {}
for g in ('original','net'):
    rows = [r for r in result if r['group'] == g]
    successes = [r for r in rows if r.get('endpointsUnique') or r.get('strictProjection') or r.get('uniqueByCommonRoots')]
    by_group[g] = dict(
        checked=len(rows), parts=len({r['h'] for r in rows}),
        evidence=list(sorted({r['code'] for r in rows})),
        samePositions=sum(r['sameEndpointPositions'] for r in rows),
        strictProjection=sum(r.get('strictProjection', False) for r in rows),
        uniqueByRange=sum(r.get('endpointsUnique', False) for r in rows),
        uniqueByCommonRoots=sum(r.get('uniqueByCommonRoots', False) for r in rows),
        certs=len(successes), certifiedParts=len({r['h'] for r in successes}),
        certifiedSpans=sum(r['spanCount'] for r in successes),
        endpointDepth=dict(Counter(r['endpointsDepth'] for r in rows if r.get('endpointsUnique'))),
        projectionDepth=dict(Counter(r['projectionDepth'] for r in rows if r.get('strictProjection'))),
        refused=[(r['h'][:8], r['edge'],r['code']) for r in rows if r not in successes])
print(json.dumps({'summary': by_group, 'rows':result}, sort_keys=True, separators=(',',':')))
