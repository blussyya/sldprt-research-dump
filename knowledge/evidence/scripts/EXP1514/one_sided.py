"""Enclose one-sided offset/plane roots at the actual interior knot."""
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from functools import lru_cache
from collections import defaultdict
import argparse
import json
from pathlib import Path
import struct

import mpmath as m
from hull_basis import inverse_bernstein, T

iv=m.iv
F=lambda x: Q(struct.unpack('<d',bytes.fromhex(x))[0])
S=lambda q: iv.mpf(q.numerator)/q.denominator
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
norm=lambda v:iv.sqrt(sum(x**2 for x in v))
sgn=lambda x:1 if x.a>0 else -1 if x.b<0 else 0


def scaled(x,power):
    def q(y,up):
        sign,mant,e,_=y
        n=(-mant if sign else mant)*10**power
        if e>=0:return n<<e
        den=1<<-e
        return -((-n)//den) if up else n//den
    return [q(x._mpi_[0],False),q(x._mpi_[1],True)]


def basis(K,p,t,side='right'):
    n=len(K)-p-1
    k=min(n-1,(bisect_left if side=='left' else bisect_right)(K,t)-1)
    assert p<=k<n and K[p]<=t<=K[n]
    A=[[Q(i==j) for j in range(p+1)] for i in range(p+1)]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j;d=K[i+p-r+1]-K[i]
            assert d
            u=(t-K[i])/d
            A[j]=[(1-u)*a+u*b for a,b in zip(A[j-1],A[j])]
    return {k-p+i:q for i,q in enumerate(A[p]) if q}


@lru_cache(4096)
def coefficients(K,p,a,b,side):
    if a==b:return [basis(K,p,a,side)]
    assert not any(a<x<b for x in K)
    points=[a+(b-a)*Q(j,p) for j in range(p+1)] if p else [(a+b)/2]
    values=[basis(K,p,t,'left' if t==b else 'right') for t in points]
    out=[]
    for lin in T(inverse_bernstein(p)):
        d=defaultdict(Q)
        for v,c in zip(values,lin):
            for k,n in v.items():d[k]+=c*n
        out.append({k:n for k,n in d.items() if n})
    return out


def derivative(net,axis):
    C,K,D=net
    if axis:C=T(C)
    U=K[axis];p=D[axis]
    out=[]
    for i,(a,b) in enumerate(zip(C,C[1:])):
        den=U[i+p+1]-U[i+1]
        # A coefficient with empty knot support is not active.
        sc=p/den if den else Q(0)
        out.append([[sc*(v-u) for u,v in zip(x,y)] for x,y in zip(a,b)])
    K=list(K);K[axis]=K[axis][1:-1]
    D=list(D);D[axis]-=1
    return out if not axis else T(out),tuple(K),tuple(D)


def hull(net,ab,cd,side):
    C,K,D=net
    A=coefficients(K[0],D[0],*ab,side)
    B=coefficients(K[1],D[1],*cd,'right')
    row=[]
    for a in A:
        for b in B:
            row.append([sum(x*y*C[i][j][k] for i,x in a.items() for j,y in b.items()) for k in range(3)])
    return [iv.mpf([S(min(v)).a,S(max(v)).b]) for v in zip(*row)]


def at(A,u,v,side):
    C,K,D=A
    a=basis(K[0],D[0],u,side);b=basis(K[1],D[1],v)
    return [sum(x*y*C[i][j][k] for i,x in a.items() for j,y in b.items()) for k in range(3)]


def check(r):
    raw=r['stored'];D=tuple(raw['degrees']);u,v=raw['grid']
    flat=[F(x) for x in raw['controls']]
    C=[[flat[(i*v+j)*3:(i*v+j+1)*3] for j in range(v)] for i in range(u)]
    K=tuple(tuple(F(x) for n,x in zip(m,k) for _ in range(n)) for m,k in raw['countKnots'])
    N=list(map(lambda x:S(F(x)),raw['normal']));P=list(map(lambda x:S(F(x)),raw['origin']));d=S(F(raw['d']))
    net=C,K,D;du=derivative(net,0);dv=derivative(net,1);duv=derivative(du,1);dvv=derivative(dv,1)
    assert r['free']==0 and 0 in K[0]
    seeds=sorted((Q(a),Q(b)) for a,b in r['seeds'])
    (a,x),(b,y)=next((A,B) for A,B in zip(seeds,seeds[1:]) if A[0]<0<B[0])
    vl=x-a*(y-x)/(b-a)
    def assess(ab,cd,side,mode):
        x,y=(hull(n,ab,cd,side) for n in (du,dv))
        c=cross(x,y);length=norm(c)
        assert length.a>0
        if mode=='derivative':
            a,b=(hull(n,ab,cd,side) for n in (duv,dvv))
            dc=[x+y for x,y in zip(cross(a,y),cross(x,b))]
            return dot(N,y)+d*(dot(N,dc)/length-dot(N,c)*dot(c,dc)/length**3)
        X=hull(net,ab,cd,side)
        off=[p+d*q/length for p,q in zip(X,c)]
        return off if mode=='point' else dot(N,[p-o for p,o in zip(off,P)])

    def signs(ab,window,side):
        lo,hi=window
        f,g=(assess(ab,(z,z),side,'residual') for z in window)
        df=assess(ab,window,side,'derivative')
        return sgn(f),sgn(g),sgn(df)

    W=(vl-Q(1,100),vl+Q(1,100))
    assert K[1][D[1]]<W[0]<W[1]<K[1][-D[1]-1] and not any(W[0]<t<W[1] for t in K[1])
    initial=tuple(signs((Q(0),Q(0)),W,side) for side in ('left','right'))
    assert all(a*b==-1 and d==b for a,b,d in initial)
    boxes={}
    for side,(lo_s,_,_) in zip(('left','right'),initial):
        lo,hi=W
        for _ in range(108):
            v=(lo+hi)/2
            q=sgn(assess((Q(0),Q(0)),(v,v),side,'residual'))
            if not q:break
            if q==lo_s:lo=v
            else:hi=v
        boxes[side]=(lo,hi)

    def poly(t):
        Q0,Q1=[at(net,0,t,s) for s in ('left','right')]
        A,B=[cross(at(du,0,t,s),at(dv,0,t,s)) for s in ('left','right')]
        return Q0==Q1, not any(cross(A,B)),dot(A,B)>0

    # The cross of the two cross-product polynomials has degree <= 4p-2.
    k=4*D[1]-2
    all_poly=[poly(W[0]+(W[1]-W[0])*i/k) for i in range(k+1)]
    same_boundary=all(x[0] for x in all_poly)
    normals_collinear=all(x[1] for x in all_poly)
    same_sense_proved=False
    if normals_collinear:
        normals=[]
        for side in ('left','right'):
            normals.append(cross(hull(du,(Q(0),Q(0)),W,side),hull(dv,(Q(0),Q(0)),W,side)))
        same_sense_proved=dot(*normals).a>0
    gap=norm([x-y for x,y in zip(*(assess((Q(0),Q(0)),boxes[side],side,'point') for side in ('left','right')))])
    vgap=S(boxes['right'][0])-S(boxes['left'][1]),S(boxes['right'][1])-S(boxes['left'][0])
    val=iv.mpf([vgap[0].a,vgap[1].b])
    near={}
    for side,t in [('left',a),('right',b)]:
        # Short one-sided free-coordinate interval: do not let any other u knot enter.
        extent=abs(t)/8
        for j in range(8):
            step=extent/(2**j);ab=(-step,Q(0)) if side=='left' else (Q(0),step)
            z=signs(ab,W,side)
            if z[0]*z[1]==-1 and z[1]==z[2]:
                near[side]={'freeWidthUnits1eMinus24':scaled(S(step),24),'signs':z};break
        else:near[side]={'refused':'no uniform branch box at knot'}
    return {'h':r['h'],'edge':r['edge'],'curve':r['curve'],'nativeDigest':r['nativeDigest'],'freeKnot':0,
            'rootBracketSignsAtKnot':initial,'nearKnotBranches':near,
            'sameBaseBoundaryPolynomial':same_boundary,'collinearNormalPolynomial':normals_collinear,
            'sameNormalSenseProved':same_sense_proved,
            'rightMinusLeftRootParameterUnits1eMinus30':scaled(val,30),
            'offsetRootDistanceUnits1eMinus24Metres':scaled(gap,24),
            'joint':('exact common root by identical oriented signed-distance function'
                     if same_boundary and normals_collinear and same_sense_proved else
                     'disjoint offset root positions' if gap.a>0 else 'unresolved exact joint')}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--digits',type=int,default=65);a=p.parse_args();iv.dps=a.digits
    for r in map(json.loads,a.input.open()):
        if r['h'].startswith('f666f342') and r['edge'] in (1682,11522):
            print(json.dumps(check(r),separators=(',',':')),flush=True)
