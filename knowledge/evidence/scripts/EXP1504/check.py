"""Check exact minor-root bisectors at unmodified stored radial rays."""
from pathlib import Path
import json
import sys

s=Path(sys.argv[1]).read_text()
exec(s[:s.index('def audit(row):')])

def bounds(v):
    return [outward(v[0],-1),outward(v[1],1)]

def audit(r):
    v=r['raw']
    T,a,P,n=map(raw,(v['center'],v['torusAxis'],v['planePoint'],v['planeNormal']))
    R,rr=F(v['R']),F(v['r'])
    aa=dot(a,a);nn=dot(n,n);na=dot(n,a);D=dot(sub(P,T),n);B2=na*na/aa
    self_rays=[]
    for i,p in enumerate(v['vertices']):
        x=sub(raw(p),T);xa=dot(a,x);q=sub(x,mul(a,xa/aa));Q=dot(q,q)
        if not Q:continue
        N=dot(n,q)
        discpart=(rr*rr-R*R)*N*N/Q+rr*rr*B2-D*D
        discsign=algebraic_sign(2*D*R*N,discpart,Q)
        phiK=N*xa-na*Q;phiL=na*R
        if discsign!=1 or algebraic_sign(phiK,phiL,Q)!=0:continue
        A=divide(iv(N),root_bounds(Q));B=divide(iv(na),root_bounds(aa))
        u=minus(root_bounds(Q),iv(R));z=divide(iv(xa),root_bounds(aa))
        n2=plus(squared(A),squared(B))
        h=minus(iv(D),times(iv(R),A))
        disc=minus(times(iv(rr*rr),n2),squared(h))
        assert disc[0]>0
        gap=times(iv(F(2)),sqrt_iv(divide(disc,n2)))
        plane_err=minus(plus(times(A,u),times(B,z)),h)
        # The exact tangential component is zero, so this is the common distance.
        common=sqrt_iv(divide(plus(squared(plane_err),disc),n2))
        torus=minus(sqrt_iv(plus(squared(u),squared(z))),iv(rr))
        plane=divide(plane_err,root_bounds(nn))
        limits=[]
        for lr in r['limits']:
            if not lr or lr['type']!='T'or lr['point'] is None:continue
            pp=raw(lr['point']);lx=sub(pp,T);lxa=dot(lx,a);lq=sub(lx,mul(a,lxa/aa));lQ=dot(lq,lq);lN=dot(n,lq)
            if lQ==0:
                limits.append(dict(slot=lr['slot'],sameRay=False,branch=None));continue
            same_ray=not any(cross(q,lq)) and dot(q,lq)>0
            side=algebraic_sign(lN*lxa-na*lQ,na*R,lQ)
            lrad=minus(root_bounds(lQ),iv(R));lz=divide(iv(lxa),root_bounds(aa))
            t=minus(sqrt_iv(plus(squared(lrad),squared(lz))),iv(rr))
            pl=divide(iv(dot(sub(pp,P),n)),root_bounds(nn))
            delta=bounds(root_bounds(dot(sub(pp,raw(p)),sub(pp,raw(p)))))
            limits.append(dict(slot=lr['slot'],sameRay=same_ray,branch=side,
                 planeResidualMetres=bounds(pl),torusResidualMetres=bounds(t),distanceFromStoredVertexMetres=delta))
        tangent_is_rational_zero=phiK==phiL==0
        self_rays.append(dict(endpoint=i,exactBisector=True,zeroRationalTerms=tangent_is_rational_zero,
           rootSeparationMetres=bounds(gap),commonRootDistanceMetres=bounds(common),
           sourcePlaneResidualMetres=bounds(plane),sourceTorusResidualMetres=bounds(torus),typedLimits=limits))
    assert self_rays
    return {**{k:r[k]for k in ('h','group','edge','curve','code','rawDigest','fins','direct')},
        'endpoints':self_rays,'limitTypes':[p['type']if p else None for p in r['limits']]}
rows=[audit(json.loads(l))for l in Path(sys.argv[2]).open()]
print(json.dumps(rows,separators=(',',':')))
