"""Bound interpolation everywhere on the checked implicit support branch."""
from fractions import Fraction as F
from importlib.util import module_from_spec,spec_from_file_location
from math import inf,nextafter
from pathlib import Path
import json
import sys

from itertools import product

EXP=Path(sys.argv[2])
ts=spec_from_file_location('tensor',EXP/'EXP1534/tensor.py')
T=module_from_spec(ts);ts.loader.exec_module(T)
V=T.V
def bounds(a):
    x=list(a)
    return min(x),max(x)
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def negate(a):return -a[1],-a[0]
def mul(a,b):return bounds(x*y for x,y in product(a,b))
def div(a,b):
    assert b[0]*b[1]>0
    return mul(a,(1/b[1],1/b[0]))
def cut(U,n,a,b):
    assert a<b
    kk=sorted({v for v in U if a<v<b})
    assert all(U.count(v)<=n for v in kk)
    return [a,*kk,b]
def rangeM(M):
    return [bounds(v[i] for row in M for v in row)for i in range(len(M[0][0]))]
def derivatives(M,j,l):
    W=M if j==0 else T.tr(M);p=len(W)-1
    D=[[T.mul(V.sub(q,r),p/l)for r,q in zip(a,b)]for a,b in zip(W,W[1:])]
    return D if j==0 else T.tr(D)
def boundnorm(v):
    return V.root_bounds(sum(x*x for x in v))[1]
def rup(a):return nextafter(float(a),inf)

def bracket(q):
    s=q['raw'];p=s['degree'];nu,nv=s['nu'],s['nv']
    U=[[F(k)for k,m in zip(a,b)for _ in range(m)]for a,b in zip(s['knots'],s['mult'])]
    assert all(len(K)==n+i+1 for K,n,i in zip(U,(nu,nv),p))
    assert not s['rat'] and s['dim']==3
    H=[[list(map(F,s['H'][(i*nv+j)*3:(i*nv+j+1)*3]))+[F(1)]for j in range(nv)]for i in range(nu)]
    O,A=list(map(F,s['O'])),list(map(F,s['A']));R=F(s['R'])
    assert R>0 and V.sq(A)>0
    domain=[(k[d],k[n])for k,d,n in zip(U,p,(nu,nv))]
    xy=[sorted(min(b,max(a,F(z[i])))for z in q['seeds'])for i,(a,b) in enumerate(domain)]
    Y=cut(U[1],p[1],*xy[1]); d0,d1=domain[0]
    for f in map(F,('0.0001','0.001','0.01','0.05','0.25','1')):
        lo=max(d0,xy[0][0]-f*(d1-d0));hi=min(d1,xy[0][1]+f*(d1-d0))
        X=cut(U[0],p[0],lo,hi)
        slabs=[];S=None;refused=False
        for y0,y1 in zip(Y,Y[1:]):
            row=[]
            for x0,x1 in zip(X,X[1:]):
                M=T.crop(H,U,p,x0,x1,y0,y1)
                if M is None:refused=True;break
                G=T.numerator(M,O,A,R)
                if x0==lo:
                    s=-1 if min(G[0])>0 else 1 if max(G[0])<0 else 0
                    if not s or (S is not None and S!=s):refused=True;break
                    S=s
                if x1==hi and min(T.mul(G[-1],S))<=0:refused=True;break
                dx=[S*(v-w) for a,b in zip(G,G[1:])for w,v in zip(a,b)]
                if min(dx)<=0:refused=True;break
                row.append((x0,x1,M,G))
            if refused:break
            slabs.append((y0,y1,row))
        if not refused:
            return S,slabs
    raise ValueError('no exact support bracket')

def interval_sample(y,row,y0,y1,precision,sgn):
    v=(y-y0)/(y1-y0);out=[]
    for x0,x1,M,G in row:
        F0=[sgn*T.ev([[x] for x in r],v)[0]for r in G]
        if not F0[0]<=0<=F0[-1]:continue
        if F0[0]==0:l=r=F(0)
        elif F0[-1]==0:l=r=F(1)
        else:
            l,r=F(0),F(1)
            for _ in range(precision):
                m=(l+r)/2;z=T.ev([[q]for q in F0],m)[0]
                if not z:l=r=m;break
                if z<0:l=m
                else:r=m
        m=[T.ev(u,v)for u in M]
        c=[T.ev(m,l)] if l==r else T.restrict(m,l,r)
        out.append(rangeM([c])[:3])
    assert 1<=len(out)<=2
    return [(min(z[i][0]for z in out),max(z[i][1]for z in out))for i in range(3)]

def check(q,prior,bits):
    S,slabs=bracket(q)
    assert S==prior['boxDirection'] and len(slabs)==prior['yCells']
    assert all(len(r)==prior['xCells'] for _,_,r in slabs)
    record=[];baseline=[]
    for y0,y1,row in slabs:
        d=y1-y0
        P=[]
        for x0,x1,M,G in row:
            w=x1-x0
            Dx=rangeM(derivatives([[[v]for v in rr]for rr in G],0,w))[0]
            Dy=rangeM(derivatives([[[v]for v in rr]for rr in G],1,d))[0]
            assert Dx[0]*Dx[1]>0
            u=negate(div(Dy,Dx))
            Sx=rangeM(derivatives(M,0,w))[:3]
            Sy=rangeM(derivatives(M,1,d))[:3]
            P.append([plus(x,mul(y,u))for x,y in zip(Sy,Sx)])
        B=[(min(z[i][0]for z in P),max(z[i][1]for z in P)) for i in range(3)]
        r=boundnorm([hi-lo for lo,hi in B])
        speed=boundnorm([max(abs(lo),abs(hi))for lo,hi in B])
        xyz=interval_sample((y0+y1)/2,row,y0,y1,bits,S)
        half=boundnorm([(hi-lo)/2 for lo,hi in xyz])
        if baseline:
            left=interval_sample(y0,row,y0,y1,bits,S)
            assert all(max(a[0],b[0])<=min(a[1],b[1])for a,b in zip(left,baseline))
        baseline=interval_sample(y1,row,y0,y1,bits,S)
        record.append(dict(freeWidth=rup(d),chordErrorSlopeMetres=rup(r/4),
            fullSlabChordErrorMetres=rup(r*d/4),speedBoundMetresPerFreeUnit=rup(speed),
            midpointExactCoordinateRadiusMetres=rup(half)))
    return dict(h=q['h'],edge=q['edge'],code=q['code'],config=q['config'],
                slabs=record,nonRoundedPolylineRule='slope times parameter step plus endpoint enclosure')
def main():
    depth=int(sys.argv[5]);assert depth in (64,96)
    p={r['edge']:r for r in json.loads(Path(sys.argv[4]).read_text())}
    lines=[json.loads(l)for l in Path(sys.argv[3]).read_text().splitlines()]
    c=[check(q,p[q['edge']],depth)for q in lines if q['edge']in p and q['h']==p[q['edge']]['h']]
    assert len(c)==len(p)==7
    print(json.dumps(dict(depth=depth,edges=c),separators=(',',':')))
if __name__=='__main__':main()
