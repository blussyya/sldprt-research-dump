from collections import Counter
from fractions import Fraction as Q
from math import comb
from pathlib import Path
import json
import math
import struct
import sys

from sympy import Poly, QQ, Rational, symbols

ctx={};p=Path(sys.argv[1]);exec(compile(p.read_text().split('items=json.load(sys.stdin)',1)[0],str(p),'exec'),ctx)
basis=ctx['bs_basis'];deboor=ctx['deboor'];cross=ctx['cross'];sub=ctx['sub'];dot=ctx['dot']
NULL=-3.14158e13

def words(s):
    b=bytes.fromhex(s[2]);v=struct.unpack('>'+str(len(b)//8)+'d',b)
    assert all(math.isfinite(x) and x!=NULL for x in v)
    return tuple(Q(x)for x in v)

def unpack(k,m,d,n,nk):
    M=tuple(m);K=words(k);assert len(K)==len(M)>=nk
    n0=tuple(K[:nk]); assert n0==tuple(sorted(set(n0))) and all(0<x<=d+1 for x in M[:nk])
    assert all(x==0 for x in M[nk:])
    U=tuple(x for x,c in zip(n0,M[:nk])for _ in range(c));assert len(U)==n+d+1
    win=[j for j in range(d,n)if U[j]<U[j+1]]
    return U,d,n,win

def mix(a,b,c):
    return tuple(sum(x*y*row[j][i]for x,row in zip(a,c)for j,y in enumerate(b))for i in range(4))

def native_value(U,V,net,nu,nv,ui,vi,u,v):
    p,q=U[1],V[1]
    T=[net[i*nv+vi-q:i*nv+vi+1]for i in range(ui-p,ui+1)]
    bu,_=basis(U[0],p,ui,u);bv,_=basis(V[0],q,vi,v)
    H=mix(bu,bv,T)
    assert H==deboor(U[0],p,ui,u,[deboor(V[0],q,vi,v,row)for row in T])
    assert H[3]>0
    return H

def bernstein(y):
    d=len(y)-1;assert d>0
    V=[[Q(comb(d,k))*Q(i,d)**k*(1-Q(i,d))**(d-k)for k in range(d+1)]+[v]for i,v in enumerate(y)]
    for k in range(d+1):
        j=next(j for j in range(k,d+1)if V[j][k]);V[k],V[j]=V[j],V[k]
        piv=V[k][k];V[k]=[z/piv for z in V[k]]
        for i in range(d+1):
            if i==k:continue
            a=V[i][k];V[i]=[x-a*y for x,y in zip(V[i],V[k])]
    return tuple(x[-1]for x in V)

def trim(p):
    q=list(p)
    while q and q[-1]==0:q.pop()
    return q

def divmodP(a,b):
    a=trim(a);b=trim(b);assert b
    if len(a)<len(b):return [],a
    q=[Q(0)]*(len(a)-len(b)+1)
    while a and len(a)>=len(b):
        d=len(a)-len(b);c=a[-1]/b[-1];q[d]+=c
        for i,x in enumerate(b):a[d+i]-=c*x
        a=trim(a)
    return trim(q),a

def derivative(p):return trim([i*x for i,x in enumerate(p)if i])

def evaluate(p,x):
    s=Q(0)
    for a in reversed(p):s=s*x+a
    return s

def coeff_power(b):
    n=len(b)-1;p=[Q(0)]*(n+1)
    for j,v in enumerate(b):
        for k in range(j,n+1):
            p[k]+=v*comb(n,j)*comb(n-j,k-j)*((-1)**(k-j))
    return trim(p)

def sturm(p):
    a=trim(p);b=derivative(a)
    if not b:return [a]
    seq=[a,b]
    while b:
        _,r=divmodP(a,b)
        if not r:break
        b0=[-z for z in r]
        seq.append(b0);a,b=b,b0
    return seq

def changes(seq,t):
    ss=[v for p in seq if (v:=evaluate(p,t))]
    return sum((a>0)!=(b>0)for a,b in zip(ss,ss[1:]))

def isolate(coef):
    p=coeff_power(coef);assert p
    x=symbols('x')
    e=Poly.from_list([Rational(v.numerator,v.denominator)for v in p[::-1]],x,domain=QQ)
    at=[evaluate(p,Q(j))==0 for j in (0,1)]
    for i,v in enumerate(at):
        if v:
            f=[Q(-i),Q(1)]
            while p and evaluate(p,Q(i))==0:
                p,rest=divmodP(p,f);assert not rest
    if len(p)==1:
        assert e.count_roots(0,1)==sum(at)
        return at,[],0
    seq=sturm(p)
    g=seq[-1];num=len(g)-1
    if num>0:
        p,r=divmodP(p,g);assert not r
        seq=sturm(p)
    z=changes(seq,Q(0))-changes(seq,Q(1))
    todo=[(Q(0),Q(1),z)];out=[]
    while todo:
        a,b,n=todo.pop()
        if not n:continue
        if n==1 and b-a<=Q(1,1<<16):
            out.append([a,b]);continue
        # Avoid using an interior root as a Sturm endpoint.
        j=(a+b)/2
        j0=j;k=2
        while evaluate(p,j)==0:
            k+=1;j=a+(b-a)/k
        left=changes(seq,a)-changes(seq,j)
        right=changes(seq,j)-changes(seq,b)
        assert left>=0 and right>=0 and left+right==n
        todo.extend([(a,j,left),(j,b,right)])
    out.sort();assert len(out)==z and all(x[1]<=y[0]for x,y in zip(out,out[1:]))
    assert e.count_roots(0,1)==z+sum(at)
    for lo,hi in out:
        pair=[Rational(t.numerator,t.denominator)for t in (lo,hi)]
        assert e.count_roots(*pair)==1+((lo==0 and at[0]) or (hi==1 and at[1]))
    return at,[[str(a),str(b)]for a,b in out],num


def bin(x):
    if not x:return None
    n,m=abs(x.numerator),x.denominator;e=n.bit_length()-m.bit_length()
    if (n<m<<e if e>=0 else n<<(-e)<m):e-=1
    assert Q(2)**e<=abs(x)<Q(2)**(e+1)
    return [e,e+1]

def one(r):
    axes=[unpack(a['knots'],a['mult'],a['degree'],a['n'],a['nKnots']) for a in r['axes']]
    Nu,Nv=axes[0][2],axes[1][2]
    data=words(r['controls']);assert r['dim'] in (3,4) and len(data)==r['dim']*Nu*Nv
    ctrl=[data[i:i+r['dim']]for i in range(0,len(data),r['dim'])]
    if not r['rat']:ctrl=[(*x,Q(1))for x in ctrl]
    assert all(x[3]>0 for x in ctrl)
    out=[]
    for x in r['trims']:
        a=x['trim']
        assert a['degree']==1 and a['nVerts']==2 and a['dim']==2 and not a['rational'] and not a['periodic']
        k,_,_,win=unpack(a['knots'],a['mult'],1,2,a['nKnots']);assert len(win)==1
        ku,kv=win[0],win[0]+1; P=words(a['controls'])
        bounds=[words(z)[0]for z in a['param']];assert all(k[ku]<=j<=k[kv]for j in bounds)and bounds[0]!=bounds[1]
        def pv(t):
            d=(t-k[ku])/(k[kv]-k[ku]);return tuple(P[i]+d*(P[i+2]-P[i])for i in range(2))
        x0,x1=map(pv,bounds)
        eq=tuple(i for i,(u,v)in enumerate(zip(x0,x1))if u==v);assert len(eq)==1
        k1=1-eq[0]; k0=eq[0]; C=x0[k0]; A,B=sorted([x0[k1],x1[k1]])
        var,fixed=axes[k1],axes[k0];assert var[0][var[1]]<=A<B<=var[0][var[2]]
        assert fixed[0][fixed[1]]<=C<=fixed[0][fixed[2]]
        fix=next(i for i in fixed[3] if fixed[0][i]<=C<=fixed[0][i+1])
        pp=x['peer'];o=words(pp[1]);n=words(pp[2]);assert any(n)
        if pp[0]=='CYLINDER':
            radius,=words(pp[3]); assert radius>0
        def residual(H):
            z=tuple(v-H[3]*u for v,u in zip(H,o))
            if pp[0]=='PLANE':return dot(n,z)
            q=cross(n,z)
            return dot(q,q)-radius*radius*H[3]*H[3]*dot(n,n)
        counters=Counter();wins=[];endpointsZero=set()
        for i in var[3]:
            lo=max(A,var[0][i]); hi=min(B,var[0][i+1])
            if not lo<hi:continue
            def eval_at(p0):
                return native_value(*axes,ctrl,Nu,Nv,i,fix,p0,C)if k1==0 else native_value(*axes,ctrl,Nu,Nv,fix,i,C,p0)
            def fn(t):return residual(eval_at(lo+t*(hi-lo)))
            D=var[1]*(2 if pp[0]=='CYLINDER' else 1)
            pts=[fn(Q(j,D))for j in range(D+1)];coef=bernstein(pts)
            for t in (Q(1,2*D+1),Q(2*D,2*D+1)):
                assert fn(t)==sum(z*comb(D,j)*t**j*(1-t)**(D-j)for j,z in enumerate(coef))
            zero=not any(coef)
            sep=1 if min(coef)>0 else -1 if max(coef)<0 else 0
            assert not zero
            endpoints,cutRoots,nonSquarefreeDegree=isolate(coef)
            if sep:assert not cutRoots and not any(endpoints)
            g0=None
            if sep:
                QW=bernstein([eval_at(lo+Q(j,var[1])*(hi-lo))[3]for j in range(var[1]+1)])
                assert all(w>0 for w in QW)
                r0,r1=min(map(abs,coef)),max(map(abs,coef))
                if pp[0]=='PLANE':
                    g0=(bin(r0*r0/(max(QW)**2*dot(n,n))),bin(r1*r1/(min(QW)**2*dot(n,n))))
                else:
                    g0=(bin(r0/(max(QW)**2*dot(n,n))),bin(r1/(min(QW)**2*dot(n,n))))
            wins.append(dict(cell=i,zeroPolynomial=zero,strictSign=sep,peerDistanceSquaredOrRadialDifferenceBounds=g0,endpointZeros=endpoints,contactIntervals=cutRoots,repeatedFactorDegree=nonSquarefreeDegree))
            for value,check in ((lo,endpoints[0]),(hi,endpoints[1])):
                if check: endpointsZero.add(value)
            counters['openSpanContacts']+=len(cutRoots)
            counters['positiveSpan']+=1
            counters['identicalSupportSpan']+=zero
            counters['strictWholeSpanOffPeer']+=bool(sep)
        counters['distinctContactKnotEndpoints']=len(endpointsZero)
        anchor=[]
        for P in (x0,x1):
            s=P[k1];t=next(i for i in var[3] if var[0][i]<=s<=var[0][i+1])
            Q0=native_value(*axes,ctrl,Nu,Nv,t,fix,s,C)if k1==0 else native_value(*axes,ctrl,Nu,Nv,fix,t,C,s)
            denom=Q0[3];anchor.append((tuple(p/denom for p in Q0[:3]),residual(Q0)))
        V=[words(a[1]) if a is not None else None for a in x['vertices']]
        trimXYZ=[words(t)for t in a['trimPoints']]
        d0,d1=[q0[0]for q0 in anchor]
        out.append(dict(edge=x['edge'],fin=x['fin'],peer=x['peer'][0],peerSurface=x['peerSurface'],
            fixedAxis='UV'[k0],varAxis='UV'[k1],fullClosingAxis=(B-A)==var[0][var[2]]-var[0][var[1]] and r['axes'][k1]['periodic'],
            counts=counters,ranges=wins,boundsDirection=1 if x0[k1]<x1[k1] else -1,explicitEndpointsEqual=d0==d1,
            matchesActualFin=[[v is not None and p==v for v in V]for p in (d0,d1)],
            matchesTrimPoints=[[p==v for v in trimXYZ] for p in (d0,d1)],
            endpointPeerResidualBins=[bin(v)for _,v in anchor],
            actualFinDistanceSquaredBins=[[None if v is None else bin(dot(sub(p,v),sub(p,v)))for v in V]for p in (d0,d1)],
            typedTrimDistanceSquaredBins=[[bin(dot(sub(p,v),sub(p,v)))for v in trimXYZ] for p in (d0,d1)]))
    return dict(h=r['h'],face=r['face'],cfg=r['cfg'],code=r['code'],sourceHash=r['sourceHash'],results=out)

q0=lambda x:(x-Q(1,4))**2*(x-Q(3,4))*(x-1)
a0,B0,m0=isolate(bernstein([q0(Q(j,4))for j in range(5)]))
assert a0==[False,True] and len(B0)==2 and m0==1

x=json.load(sys.stdin)
print(json.dumps([one(r)for r in x],separators=(',',':'),sort_keys=True))
