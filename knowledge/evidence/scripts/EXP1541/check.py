"""Bound the one-sided native chart limits at an interior chart point."""
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from importlib.util import module_from_spec, spec_from_file_location
from math import inf,nextafter
from pathlib import Path
import json
import sys

S=Path(sys.argv[2])
sys.path.insert(0,str(S/'EXP1537'))
from check_parameters import (EDGE_IDS, add, charts, cross, dot, make_eval, mul, sub)

spec=spec_from_file_location('tensor',S/'EXP1534/tensor.py')
T=module_from_spec(spec);spec.loader.exec_module(T)
V=T.V
def iv(x):return F(x),F(x)
def addI(a,b):return a[0]+b[0],a[1]+b[1]
def subI(a,b):return a[0]-b[1],a[1]-b[0]
def mulI(a,b):
    z=[u*v for u in a for v in b]
    return min(z),max(z)
def dotI(a,b):
    t=iv(0)
    for x,y in zip(a,b):t=addI(t,mulI(x,y))
    return t
def absbound(a):return max(map(abs,a))
def dec(a):return result(*a)
def result(lo,hi):return [nextafter(float(lo),-inf),nextafter(float(hi),inf)]
def hull(x):
    a=list(x)
    return min(a),max(a)
def ranges(M):
    return [hull(x[j]for row in M for x in row)for j in range(len(M[0][0]))]
def deriv(M,j,span):
    r=M if j==0 else T.tr(M);n=len(r)-1
    d=[[T.mul(sub(y,x),n/span)for x,y in zip(a,b)]for a,b in zip(r,r[1:])]
    return d if j==0 else T.tr(d)
def ev(M):return T.ev([T.ev(row,F(1,2))for row in M],F(1,2))[0]
def sq(a):
    p=max(F(0),a[0],-a[1])
    q=absbound(a)
    return p*p,q*q
def dist(a,b):
    v=[sq(subI(x,y))for x,y in zip(a,b)]
    return V.root_bounds(sum(x[0]for x in v))[0],V.root_bounds(sum(x[1]for x in v))[1]

def decimals(q):
    a=q['paramArchive'];s=q['raw']
    sites=charts(q,96,details=True)
    with localcontext() as ctx:
        ctx.prec=96
        B,_,_=make_eval(s)
        xyz=[list(map(D,p)) for p in a['xyz']]
        O,A=list(map(D,s['O'])),list(map(D,s['A']));a2=dot(A,A);R=D(s['R'])
        out=[]
        for j,P in enumerate(xyz[1:-1],1):
            dirs=[sub(P,xyz[j-1]),sub(xyz[j+1],P)]
            roots=[]
            for N in dirs:
                u,v=sites[j]
                for _ in range(12):
                    X,du,dv=B(u,v)
                    r=sub(X,O);r=sub(r,mul(A,dot(r,A)/a2))
                    g=dot(r,r)-R*R;g0=2*dot(r,du);g1=2*dot(r,dv)
                    h=dot(sub(X,P),N);h0=dot(du,N);h1=dot(dv,N)
                    det=g0*h1-g1*h0
                    assert det
                    u-=(g*h1-h*g1)/det
                    v-=(h*g0-g*h0)/det
                roots.append([F(u),F(v)])
            out.append(roots)
    return out

def check(q,bits):
    s=q['raw'];p=s['degree'];nu,nv=s['nu'],s['nv']
    assert s['dim']==3 and not s['rat']
    U=[[F(k)for k,m in zip(x,y)for _ in range(m)]for x,y in zip(s['knots'],s['mult'])]
    H=[[list(map(F,s['H'][(i*nv+j)*3:(i*nv+j+1)*3]))+[F(1)]for j in range(nv)]for i in range(nu)]
    O,A=list(map(F,s['O'])),list(map(F,s['A']));R=F(s['R'])
    X=[list(map(F,j))for j in q['paramArchive']['xyz']]
    h=F(1,2**bits)
    def certify(j,N,uv):
        assert dot(N,N)>0
        center=[F(round(x/h))*h for x in uv];u,v=center
        box=[[u-h,u+h],[v-h,v+h]]
        M=T.crop(H,U,p,*box[0],*box[1])
        assert M is not None
        G=[[[y] for y in x]for x in T.numerator(M,O,A,R)]
        W=[[[dot(sub(x[:3],X[j]),N)]for x in row]for row in M]
        J=[[deriv(g,k,2*h)for k in range(2)]for g in (G,W)]
        (a,b),(c,d)=[[ev(x)for x in row]for row in J];de=a*d-b*c;assert de
        nj=[[d/de,-b/de],[-c/de,a/de]]
        jf=[[ranges(x)[0]for x in row]for row in J]
        K=[[subI(iv(i==k),dotI(list(map(iv,row)),[jf[x][k]for x in range(2)]))
            for k in range(2)]for i,row in enumerate(nj)]
        condition=max(sum(absbound(k)for k in row)for row in K)
        assert condition<1
        d0=[ev(G),ev(W)]
        for row,ks in zip(nj,K):
            lo,hi=addI(iv(-dot(row,d0)),dotI(ks,[(-h,h),(-h,h)]))
            assert -h<lo<=hi<h
        return box,ranges(M)[:3],condition

    report=[]
    prev=None
    for j,uv in enumerate(decimals(q),1):
        dirs=[sub(X[j],X[j-1]),sub(X[j+1],X[j])]
        (A0,Y,k0),(A1,Z,k1)=[certify(j,n,x)for n,x in zip(dirs,uv)]
        assert q['orient']['edgeSense']==1
        v=(min(A0[1][0],A1[1][0]),max(A0[1][1],A1[1][1]))
        assert prev is None or prev<v[0]
        prev=v[1]
        gap=dist(Y,Z)
        ds=[subI(x,y) for x,y in zip(A1,A0)]
        mismatch=any(lo*hi>0 for lo,hi in ds)
        assert mismatch==(gap[0]>0)
        same_box,replayed,same_contraction=certify(j,mul(dirs[0],-3),uv[0])
        assert same_box==A0 and replayed==Y and same_contraction==k0
        assert dist(Y,replayed)[0]==0
        report.append(dict(chartIndex=j,sourcePlanesDistinct=any(T.sgn(x)for x in cross(dirs[0],dirs[1])),
               rightMinusLeftU=dec(ds[0]),rightMinusLeftV=dec(ds[1]),
               rootDistanceMetres=result(*gap),disjoint=mismatch,
               scaledPlaneControlHasGap=False,contractionUpper=nextafter(float(max(k0,k1)),inf)))
    return dict(h=q['h'],code=q['code'],edge=q['edge'],config=q['config'],joins=report)
def main():
    bits=int(sys.argv[4]);assert bits in (96,118)
    a=[json.loads(l)for l in Path(sys.argv[3]).read_text().splitlines()]
    b=[check(q,bits)for q in a if q['h'].startswith('86514282') and q['edge'] in EDGE_IDS]
    assert len(b)==7
    print(json.dumps(dict(halfWidthBits=bits,edges=b),separators=(',',':')))
if __name__=='__main__':main()
