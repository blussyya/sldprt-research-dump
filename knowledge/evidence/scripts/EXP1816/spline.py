from fractions import Fraction as Q
from functools import cache
import json,lzma,sys

def basis(knots,p,n,t,k):
    @cache
    def w(i,j):
        if not i<=k<=i+j:
            return Q(0)
        if not j:
            return Q(i==k)
        a,b=knots[i+j]-knots[i],knots[i+j+1]-knots[i+1]
        return ((t-knots[i])*w(i,j-1)/a if a else 0)+((knots[i+j+1]-t)*w(i+1,j-1)/b if b else 0)
    return tuple(w(i,p) for i in range(n))

def eval_basis(points,weights):
    return tuple(sum(a*x for a,x in zip(weights,col) if a) for col in zip(*points))

def cell(knots,p,n,t):
    return next(k for k in range(p,n) if knots[k]<=t<knots[k+1] or
                (t==knots[n]==knots[k+1] and knots[k]<t))

def de_boor(points,knots,p,t,k):
    a=list(points[k-p:k+1])
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            t0,t1=knots[i],knots[i+p-r+1]
            u=(t-t0)/(t1-t0)
            a[j]=tuple((1-u)*x+u*y for x,y in zip(a[j-1],a[j]))
    return a[p]

def derive(points,k,p):
    out=[]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        den=k[i+p+1]-k[i+1]
        out.append(tuple((y-x)*p/den if den else Q(0) for x,y in zip(a,b)))
    return out,k[1:-1],p-1

def side(points,k,p,t):
    j=cell(k,p,len(points),t)
    a=eval_basis(points,basis(k,p,len(points),t,j))
    assert a==de_boor(points,k,p,t,j)
    return a

def exponent(q):
    assert q>0
    i=0
    while q<4**i if i>=0 else q<Q(1,4**(-i)):
        i-=1
    while q>= (Q(4**(i+1)) if i+1>=0 else Q(1,4**(-i-1))):
        i+=1
    return i
