"""Certify a nonzero Gaussian-curvature numerator on each guarded rational cell."""
import hashlib
import json
import sys
from functools import lru_cache
from fractions import Fraction as F


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def mul(a, c):
    return tuple(x*c for x in a)


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def basis(knots, degree, count, t):
    assert len(knots)==degree+count+1 and knots[degree]<t<knots[count] and t not in knots

    @lru_cache(maxsize=None)
    def b(i, d, r):
        if not d:
            return F(knots[i]<=t<knots[i+1]) if not r else F(0)
        x, y = knots[i+d]-knots[i], knots[i+d+1]-knots[i+1]
        if r:
            return (d/x*b(i,d-1,r-1) if x else 0)-(d/y*b(i+1,d-1,r-1) if y else 0)
        return ((t-knots[i])/x*b(i,d-1,0) if x else 0)+((knots[i+d+1]-t)/y*b(i+1,d-1,0) if y else 0)

    out = tuple(tuple(b(i,degree,r) for i in range(count)) for r in range(3))
    assert sum(out[0])==1 and sum(out[1])==sum(out[2])==0
    assert all(x>=0 for x in out[0])
    return out


def evaluate(c, ub, vb):
    def h(du,dv):
        return tuple(sum(c[i][j][k]*ub[du][i]*vb[dv][j]
                         for i in range(len(c)) for j in range(len(c[i]))) for k in range(4))
    A, Au, Av, Auu, Auv, Avv = (h(*k) for k in [(0,0),(1,0),(0,1),(2,0),(1,1),(0,2)])
    w = A[3]
    assert w>0
    S = mul(A[:3],1/w)
    Su = mul(sub(Au[:3],mul(S,Au[3])),1/w)
    Sv = mul(sub(Av[:3],mul(S,Av[3])),1/w)

    def second(A2, dS1, w2, dS2, w1):
        return mul(sub(sub(sub(A2[:3],mul(S,A2[3])),mul(dS1,w2)),mul(dS2,w1)),1/w)

    Suu, Suv, Svv = (second(Auu,Su,Au[3],Su,Au[3]),second(Auv,Su,Av[3],Sv,Au[3]),
                    second(Avv,Sv,Av[3],Sv,Av[3]))
    N = cross(Su,Sv)
    return dot(N,N),dot(N,Suu)*dot(N,Svv)-dot(N,Suv)**2


def digest(xs):
    return hashlib.sha256(json.dumps(xs,separators=(',',':')).encode()).hexdigest()


def check(r):
    assert r['key']=='v' and r['rows']==3 and len(r['controls'])==r['rows']*r['cols']*4
    a = tuple(map(F,r['controls']))
    c = [[a[(i*r['cols']+j)*4:(i*r['cols']+j+1)*4]for j in range(r['cols'])]for i in range(r['rows'])]
    assert all(x[3]>0 for row in c for x in row)
    u = [F(0)]*3+[F(1)]*3
    kv = tuple(map(F,r['knots']))
    v = [x for x,n in zip(kv,r['mult']) for _ in range(n)]
    n, degree = r['cols'],r['degree']
    assert len(v)==n+degree+1 and r['mult'][0]==r['mult'][-1]==degree+1
    checked=[]
    for k,(s,t) in enumerate(zip(kv,kv[1:])):
        uv = [(F(1,2),(s+t)/2),(F(1,3),(s*2+t)/3)]
        witnesses = [evaluate(c,basis(u,2,3,x),basis(v,degree,n,y))for x,y in uv]
        checked.append(dict(span=k,normal=[bool(w) for w,_ in witnesses],
                            numeratorSign=[int(w>0)-int(w<0) for _,w in witnesses],
                            witnessDigest=digest([[str(w),str(z)]for w,z in witnesses])))
    return dict(h=r['h'],node=r['node'],count=n,p=degree,faces=r['faces'],checked=checked)


def control(surface,expected):
    b=basis([F(0)]*2+[F(1)]*2,1,2,F(1,2))
    n,k=evaluate(surface,b,b)
    assert n>0 and k==expected


control([[(0,0,0,1),(0,1,0,1)],[(1,0,0,1),(1,1,0,1)]],0)
control([[(0,0,0,1),(0,1,0,1)],[(1,0,0,1),(1,1,1,1)]],-1)
print(json.dumps(sorted((check(r)for r in json.load(sys.stdin)),key=lambda r:(r['h'],r['node'])),
                 separators=(',',':'),sort_keys=True))
