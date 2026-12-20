"""Certify bounded tensor root boxes on raw B-spline and cylinder supports."""
from fractions import Fraction as F
from math import comb,nextafter
from pathlib import Path
import importlib.util
import hashlib
import json
import sys

sp=importlib.util.spec_from_file_location('swept_exact',sys.argv[1])
V=importlib.util.module_from_spec(sp)
sp.loader.exec_module(V)
def tr(a):return list(map(list,zip(*a)))
def sgn(x):return (x>0)-(x<0)
def plus(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,w):return [x*w for x in a]
def ev(a,u):
    a=list(a)
    while len(a)>1:a=[plus(mul(x,1-u),mul(y,u))for x,y in zip(a,a[1:])]
    return a[0]
def split(a,t):
    l=[a[0]];r=[a[-1]]
    while len(a)>1:
        a=[plus(mul(x,1-t),mul(y,t))for x,y in zip(a,a[1:])]
        l.append(a[0]);r.append(a[-1])
    return l,r[::-1]
def restrict(a,t0,t1):
    left,_=split(a,t1)
    return left if t0==0 else split(left,t0/t1)[1]

def crop(raw,U,p,x0,x1,y0,y1):
    a=[V.clip(row,U[1],p[1],y0,y1)for row in raw]
    if any(x is None or len(x)!=p[1]+1 for x in a):return None
    b=[V.clip(col,U[0],p[0],x0,x1)for col in tr(a)]
    if any(x is None or len(x)!=p[0]+1 for x in b):return None
    return tr(b)

def numerator(a,O,axis,r):
    p=len(a)-1;q=len(a[0])-1
    w=[[x[3]for x in row]for row in a]
    h=[[V.cross(V.sub(x[:3],mul(O,x[3])),axis)for x in row]for row in a]
    out=[[F(0)for _ in range(2*q+1)]for _ in range(2*p+1)]
    k=V.sq(axis)*r*r
    wu=[[F(comb(p,i)*comb(p,j),comb(2*p,i+j))for j in range(p+1)]for i in range(p+1)]
    wv=[[F(comb(q,i)*comb(q,j),comb(2*q,i+j))for j in range(q+1)]for i in range(q+1)]
    for i in range(p+1):
        for j in range(q+1):
            for x in range(p+1):
                for y in range(q+1):
                    out[i+x][j+y]+=wu[i][x]*wv[j][y]*(V.dot(h[i][j],h[x][y])-k*w[i][j]*w[x][y])
    return out

def cert(G):
    for s in (-1,1):
        if all(s*v<0 for v in G[0])and all(s*v>0 for v in G[-1])and all(
            s*(z-x)>0 for before,after in zip(G,G[1:])for x,z in zip(before,after)):
            return s
    return 0

