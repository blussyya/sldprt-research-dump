"""Compare homogeneous controls after crop, knot insertion or a degree-one chart extension."""
import json
import sys
import numpy as np
from scipy.interpolate import BSpline


T=2e-12


def axes(s):
    return [np.array(s['ku'],dtype=float),np.array(s['kv'],dtype=float)], [s['du'],s['dv']]


def hom(s):
    xyz=np.array(s['ctrl'],dtype=float)
    w=np.asarray(s['weights'],dtype=float) if s['weights'] is not None else np.ones(xyz.shape[:2])
    return np.concatenate((xyz*w[:,:,None],w[:,:,None]),axis=2)


def reconcile(A,B):
    old=np.array(A,copy=True)
    for v in np.unique(B):
        gaps=np.abs(old-v)
        old[gaps<T*max(1,abs(v))]=v
    return old,float(np.max(np.abs(old-A)))


def update(ctrl, knots, target, degree, axis):
    c=np.moveaxis(ctrl,axis,0)
    t,snap=reconcile(knots,target)
    src=BSpline(t,c,degree)
    lo,hi=target[degree],target[-degree-1]
    if t[degree]>lo or t[-degree-1]<hi:
        if degree != 1:
            raise ValueError('extension is not degree one')
        # The Greville sites are the actual interpolation sites for degree one.
        vals=target[1:-1]
        return np.moveaxis(src(vals),0,axis),target,'linear extension',snap
    for endpoint in [lo,hi]:
        extra=degree+1-int(np.count_nonzero(src.t==endpoint))
        if extra>0:
            src=src.insert_knot(endpoint,extra)
    a=np.flatnonzero(src.t==lo)[0]
    b=np.flatnonzero(src.t==hi)[-1]+1
    sliced=src.t[a:b]
    c0=src.c[a:a+len(sliced)-degree-1]
    if not len(c0):
        raise ValueError('empty crop')
    B=BSpline(sliced,c0,degree)
    for k in np.unique(target):
        extra=int(np.count_nonzero(target==k))-int(np.count_nonzero(B.t==k))
        if extra>0:
            B=B.insert_knot(k,extra)
    return np.moveaxis(B.c,0,axis),B.t,'restriction',snap


def verify(old,new):
    V,P=axes(old); Z,Q=axes(new)
    if P!=Q:
        raise ValueError('degree mismatch')
    N=hom(new); C=hom(old)
    snap=0
    modes=[]
    for axis in [0,1]:
        C,K,mode,eps=update(C,V[axis],Z[axis],P[axis],axis)
        snap=max(snap,eps)
        modes.append(mode)
        if not np.array_equal(K,Z[axis]):
            N,X,mode2,eps2=update(N,Z[axis],K,P[axis],axis)
            snap=max(snap,eps2)
            if not np.array_equal(K,X):
                raise ValueError('different knot vectors after insertion')
    if C.shape!=N.shape:
        raise ValueError('different net sizes')
    U=C/C[0,0,3]
    W=N/N[0,0,3]
    dx=np.linalg.norm(U[:,:,:3]/U[:,:,3:]-W[:,:,:3]/W[:,:,3:],axis=2)
    dw=np.abs(U[:,:,3]-W[:,:,3])
    return dict(modes=modes,netSize=list(U.shape[:2]),maxKnotSnap=snap,
                maxControlError=float(dx.max()),maxWeightError=float(dw.max()))


def every_span(old, new):
    U, P = axes(old)
    V, Q = axes(new)
    X, Y = hom(old), hom(new)
    sites = []
    for axis in (0, 1):
        lo, hi = V[axis][Q[axis]], V[axis][-Q[axis]-1]
        split = np.unique(np.concatenate(([lo, hi], U[axis], V[axis])))
        split = split[(split >= lo) & (split <= hi)]
        sites.append(np.unique(np.concatenate([split] + [
            split[:-1] + (split[1:] - split[:-1]) * fraction
            for fraction in (.05, .125, .25, .5, .75, .875, .95)])))
    worst = 0
    old_u = BSpline(U[0], X, P[0], extrapolate=True)
    new_u = BSpline(V[0], Y, Q[0], extrapolate=True)
    for u in sites[0]:
        old_h = BSpline(U[1], old_u(u), P[1], extrapolate=True)(sites[1])
        new_h = BSpline(V[1], new_u(u), Q[1], extrapolate=True)(sites[1])
        residual = np.linalg.norm(old_h[:, :3] / old_h[:, 3:] - new_h[:, :3] / new_h[:, 3:], axis=1)
        worst = max(worst, float(residual.max()))
    return dict(sites=len(sites[0])*len(sites[1]), maxDistance=worst)


def main(before):
    a=json.load(before)
    D=[]
    for row in a:
        for q in row['unjoined']:
            for c in q['spatial']:
                d=c['sampled']
                if not d:
                    continue
                r=dict(file=row['file'][:8],code=row['code'],face=q['face'],sourceFace=c['source'],
                       chart=d['sharedChart'],ranges=d['chartInput'],distance=d['spatial'],
                       scalarResidual=c['absStoredResidual'])
                S,T0=d['basisControls']['old'],d['basisControls']['replacement']
                try:
                    r['checked']=verify(S,T0)
                    r['knotSpanSample']=every_span(S,T0)
                except (ValueError, IndexError, FloatingPointError) as e:
                    r['failure']=str(e)
                D.append(r)
    print(json.dumps(D,sort_keys=True,indent=1))


if __name__=='__main__':
    main(sys.stdin if len(sys.argv)==1 else open(sys.argv[1]))
