"""Check the EDGE 1046 spline-side path against both literal cone laws."""
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import sys


def definitions(path, marker, args):
    source = path.read_text()
    old = sys.argv
    sys.argv = [str(path), *args]
    env = {}
    try:
        exec(compile(source[:source.index(marker)], str(path), 'exec'), env)
    finally:
        sys.argv = old
    return env


root = Path(sys.argv[1])
spline = definitions(root/'EXP1790/eval.py', 'rows=json.load', [str(root)])
analytic = definitions(root/'EXP1793/check.py', 'rows=json.load', [str(root)])
numbers, axis_for, shape, boor, cox, evaluate, direct = [
    spline[k] for k in ('numbers', 'axis_for', 'shape', 'boor', 'cox', 'evaluate', 'direct')
]
exact, dot, minus, sign = [analytic[k] for k in ('exact','dot','minus','sgn')]
rows = json.load(sys.stdin)
prior = json.load(open(sys.argv[2]))
hits = {}
for item, old in zip(rows, prior, strict=True):
    for fin in item['finsWithAlternative']:
        obj = fin[-1]
        g = obj.pop('geometrySource')
        a = obj.pop('analyticPayload')
        if item['h'][:8] == '3c4752f1' and fin[0] == 1046:
            assert (g is None) != (a is None)
            hits['spline' if g is not None else 'cone'] = (fin[:3], g or a, item['h'], item['body'])
    assert item == old
(fi, g, source, body), (fj, a, cone_source, cone_body) = hits['spline'], hits['cone']
assert source == cone_source and body == cone_body == 2
assert fi[0] == fj[0] == 1046 and fi[1] != fj[1] and fj[2] == 1197 and a['kind'] == 'CONE'
cone = {key: exact(value) for key,value in a['words'].items()}
O = cone['pvec']
A, X = cone['axis'], cone['x_axis']
assert dot(A,A) == dot(X,X) == 1 and dot(A,X) == 0
R, = cone['radius']
s, = cone['sin_half_angle']
c, = cone['cos_half_angle']
assert R > 0 and c != 0 and s != 0
k = s/c
err,S = shape(g['grid'])
assert not err
T = axis_for(g['uv'])
raw = numbers(g['uv']['c'])
assert len(raw) == 2*T[1]
P = list(zip(raw[::2],raw[1::2],strict=True))
ends = [numbers(x)[0] for x in g['par']]
assert T[2][1] <= min(ends) < max(ends) <= T[2][T[1]]
ts = sorted({*ends,*[x for x in T[2] if min(ends)<x<max(ends)]})
assert all(T[2].count(x) <= T[0] for x in ts[1:-1])


def uv(t):
    p,w = boor(T,t)
    assert (p,w) == cox(T,t)
    return tuple(sum(P[j][axis]*b for j,b in enumerate(w,p)) for axis in range(2))


def residual(point):
    W = minus(point,O)
    z = dot(W,A)
    radial_square = dot(W,W)-z*z
    return [sign(radial_square-(R+q*k*z)**2) for q in (1,-1)]


def point(u,v):
    q = evaluate(S,u,v)
    assert q is not None and q == direct(S,u,v) == evaluate(S,u,v,alternate=True)
    return q


def sample(a,b,f):
    return tuple(x+f*(y-x) for x,y in zip(a,b,strict=True))


out = []
for p,q in zip(ts,ts[1:]):
    L,H = uv(p),uv(q)
    assert uv((p+q)/2) == sample(L,H,Q(1,2))
    j = {Q(0),Q(1)}
    for idx,(degree,count,knots,original,extended) in enumerate(S[0]):
        lo,hi = sorted((L[idx],H[idx]))
        assert max(knots[degree],original[0],extended[0]) <= lo <= hi <= min(knots[count],original[1],extended[1])
        for t in set(knots):
            if lo < t < hi:
                j.add((t-L[idx])/(H[idx]-L[idx]))
            if lo < hi and lo <= t <= hi and knots[degree] < t < knots[count]:
                assert knots.count(t) <= degree
    cuts = sorted(j)
    for l,r in zip(cuts,cuts[1:]):
        tests = []
        for f in (Q(1,4),Q(1,2),Q(3,4)):
            t = l+f*(r-l)
            v = sample(L,H,t)
            assert v == uv(p+t*(q-p))
            tests.append(residual(point(*v)))
        out.append(tests)
midpoints = Counter(tuple(x[1]) for x in out)
holds = [sum(any(x[i] for x in row) for row in out) for i in range(2)]
pp = [point(*uv(t)) for t in ends]
ff = list(map(numbers,g['fin']))
tt = list(map(numbers,g['trim']))
ct = list(map(exact,a['sourceTrim']))
cf = list(map(exact,a['sourceFIN']))
print(json.dumps(dict(file=source,body=body,spline=fi,cone=fj,splineSupport=g['surf'],coneSupport=a['surface'],
    clippedUvPieces=len(ts)-1,tensorPieces=len(out),midpointSigns=[[list(s),n] for s,n in sorted(midpoints.items())],
    piecesWithNonzeroWitnessBySlope=holds,signsByPiece=out,
    evaluatedSplineConeSigns=[residual(x) for x in pp],ownedSplinePointsConeSigns=[residual(x) for x in ff],
    ownOrderedFinMatches=[x==y for x,y in zip(pp,ff,strict=True)],
    ownOrderedTrimMatches=[x==y for x,y in zip(pp,tt,strict=True)],
    reversePeerFinWordMatches=[x==y for x,y in zip(ff,cf[::-1],strict=True)],
    declaredConeTrimMatchesItsFins=[x==y for x,y in zip(ct,cf,strict=True)]),
    sort_keys=True,separators=(',',':')))
