from functools import lru_cache
from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from math import comb

def T(a):
    return list(map(list,zip(*a)))

@lru_cache(None)
def inverse_bernstein(p):
    x=[Q(j,p) for j in range(p+1)] if p else [Q(0)]
    A=[[Q(comb(p,i))*t**i*(1-t)**(p-i) for i in range(p+1)] +
       [Q(j==i) for i in range(p+1)] for j,t in enumerate(x)]
    for i in range(p+1):
        d=A[i][i]; A[i]=[v/d for v in A[i]]
        for j in range(p+1):
            if j!=i:
                d=A[j][i]; A[j]=[a-d*b for a,b in zip(A[j],A[i])]
    return T([q[p+1:] for q in A])


def basis(U,p,t):
    n=len(U)-p-1
    k=min(n-1,bisect_right(U,t)-1)
    if not p<=k<n or not U[p]<=t<=U[n]:
        raise ValueError('out of occupied domain')
    a=[[Q(i==j) for j in range(p+1)] for i in range(p+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            d=U[i+p-r+1]-U[i]
            if not d: raise ValueError('degenerate de Boor denominator')
            h=(t-U[i])/d
            a[j]=[(1-h)*v+h*w for v,w in zip(a[j-1],a[j])]
    return {k-p+j:v for j,v in enumerate(a[p]) if v}


@lru_cache(8192)
def coefficients(U,p,a,b):
    if a==b:return (basis(U,p,a),)
    xs=[a+(b-a)*Q(j,p) for j in range(p+1)] if p else [a]
    if any(a<t<b for t in U):
        raise ValueError('box crosses a knot')
    values=[basis(U,p,t) for t in xs]
    result=[]
    for lin in T(inverse_bernstein(p)):
        r=defaultdict(Q)
        for w,vals in zip(lin,values):
            for i,v in vals.items():r[i]+=w*v
        result.append({k:v for k,v in r.items() if v})
    return tuple(result)


