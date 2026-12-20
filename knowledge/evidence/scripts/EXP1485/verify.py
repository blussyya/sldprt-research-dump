"""Bound cylinder cuts on the original homogeneous swept section."""
from fractions import Fraction as F
import json
from math import inf, isqrt, nextafter
from pathlib import Path
import sys

dot=lambda a,b:sum(x*y for x,y in zip(a,b))
cross=lambda a,b:[a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3]for j in range(3)]
add=lambda a,b:[x+y for x,y in zip(a,b)]
sub=lambda a,b:[x-y for x,y in zip(a,b)]
mul=lambda a,s:[x*s for x in a]
sq=lambda a:dot(a,a)
sgn=lambda a:(a>0)-(a<0)
raw=lambda a:list(map(F,a))
up=lambda a:nextafter(float(a),inf)
down=lambda a:nextafter(float(a),-inf)


def root_bounds(x):
    assert x>=0
    s=2**256
    floor=isqrt((x.numerator*s*s)//x.denominator)
    return F(floor,s),F(floor+1,s)


def insert(A,U,p,x):
    k=max(i for i,t in enumerate(U)if t<=x)
    s=U.count(x)
    B=[]
    for i in range(len(A)+1):
        if i<=k-p:B.append(A[i])
        elif i>=k-s+1:B.append(A[i-1])
        else:
            t=(x-U[i])/(U[i+p]-U[i])
            B.append(add(mul(A[i-1],1-t),mul(A[i],t)))
    V=U[:]
    V.insert(k+1,x)
    return B,V


def clip(A,U,p,a,b):
    if not U[p]<=a<b<=U[len(A)]:
        return None
    if any(a<x<b and i+p<len(U)and x==U[i+p]for i,x in enumerate(U)):
        return None
    for x in (a,b):
        if U[p]<x<U[len(A)]:
            while U.count(x)<p+1:A,U=insert(A,U,p,x)
    j=max(i for i,t in enumerate(U)if t==a)-p
    k=U.index(b)-1
    return A[j:k+1] if 0<=j<=k<len(A) else None


def point(A,U,p,u):
    k=max(i for i in range(p,len(A))if U[i]<=u)
    W=A[k-p:k+1]
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            t=(u-U[i])/(U[i+p-r+1]-U[i])
            W[j]=add(mul(W[j-1],1-t),mul(W[j],t))
    return mul(W[p][:3],1/W[p][3])


def check(l):
    info={k:l[k]for k in ('h','edge','code','group','curve')}
    def stop(why,**e):return {**info,'status':why,**e}
    if l.get('refused'):return stop(l['refused'])
    if not l['ownerUnique'] or l['kind']!='B_CURVE' or l['section']['closed']:
        return stop('unsupported section')
    sec=l['section']
    m,k=sec['m'],sec['k']
    if len(m)!=len(k)or any(t<0 or(t and v is None)for v,t in zip(k,m)):
        return stop('unusable knot slots')
    occupied=[(F(v),t)for v,t in zip(k,m)if t]
    if any(a[0]>=b[0] for a,b in zip(occupied,occupied[1:])):
        return stop('knot values not increasing')
    U=[v for v,t in occupied for _ in range(t)]
    p=sec['degree']
    dim=sec['dim']
    q=raw(sec['ctrl'])
    if len(U)!=sec['n']+p+1 or len(q)!=sec['n']*dim or dim!=(4 if sec['rational']else 3):
        return stop('invalid control layout')
    A=[q[i:i+dim]+([]if dim==4 else[F(1)])for i in range(0,len(q),dim)]
    if any(a[3]<=0 for a in A):return stop('nonpositive weight')
    d0,d1=U[p],U[len(A)]
    if U.count(d0)!=p+1 or U.count(d1)!=p+1:return stop('unclamped section')
    r=l['raw']
    O,D,a=map(raw,(r['p'],r['d'],r['a']))
    R=F(r['r'])
    n=cross(D,a)
    n2,a2=sq(n),sq(a)
    if not n2 or R<=0:return stop('parallel generator or invalid radius')
    geom=lambda u:point(A,U,p,u)
    seed=l['vus']
    if not seed or any(x is None for x in seed):return stop('native endpoints unavailable')
    verts=[raw(x[0])for x in l['vertices']]
    uu=[min(d1,max(d0,F(u)))for u in seed]
    clamp=[float(abs(F(u)-v))for u,v in zip(seed,uu)]

    def root_error(u,v,sign):
        q=geom(u)
        b=cross(sub(q,O),a)
        delta=n2*(a2*R*R-sq(b))+dot(b,n)**2
        if delta<0:return None
        sq0,sq1=root_bounds(delta)
        t=[(-dot(b,n)+sign*x)/n2 for x in (sq0,sq1)]
        dis=[sub(add(q,mul(D,x)),v)for x in t]
        upper=root_bounds(max(map(sq,dis)))[1]
        lower=root_bounds(max(F(0),min(map(sq,dis))-sq(sub(*dis))))[0]
        return max(0,down(lower)),up(upper)

    def radius_error(v):
        q=cross(sub(v,O),a)
        lo,hi=root_bounds(sq(q)/a2)
        return down(lo-R),up(hi-R)

    # A stored point chooses its side of the cylinder even if rounded off the support.
    side=lambda v:sgn(dot(cross(sub(v,O),a),n))
    signs=list(map(side,verts))
    if not(signs[0] and signs[0]==signs[1]):
        return stop('vertex root signs differ',signs=signs,vertexCylinderError=list(map(radius_error,verts)),nativeDigest=l['nativeDigest'])
    sign=signs[0]
    err=[root_error(u,v,sign)for u,v in zip(uu,verts)]

    # Invert one sweep-invariant coordinate near the vertex-derived seed.
    # Keep the better feasible point; this does not prove nearest-point uniqueness.
    lateral=cross(D,n)
    for j,(u,v)in enumerate(zip(uu,verts)):
        step=(d1-d0)*F(1,10**8)
        lo,hi=max(d0,u-step),min(d1,u+step)
        for normal in (n,lateral):
            level=dot(v,normal)
            f=lambda t:dot(geom(t),normal)-level
            x,y=lo,hi
            left,right=f(x),f(y)
            if left*right>0:continue
            for _ in range(80):
                mid=(x+y)/2
                fm=f(mid)
                if fm==0:x=y=mid;break
                if left*fm>0:x,left=mid,fm
                else:y,right=mid,fm
            t=(x+y)/2
            e=root_error(t,v,sign)
            if e is not None and (err[j] is None or e[1]<err[j][1]):
                uu[j],err[j]=t,e

    subA=clip(A,U,p,*sorted(uu))
    if not subA:return stop('edge knot bounds refused',signs=signs,vertexError=err,clampParameters=clamp)
    def margin(C):
        w=max(abs(dot(sub(mul(c[:3],1/c[3]),O),n))for c in C)
        return R*R-w*w/n2
    gap=margin(subA)
    globalGap=margin(A)
    inside=[];outside=0;wrong=0;noRoot=0
    lo,hi=sorted(uu)
    for u,z in l['chart']:
        v=raw(z);t=F(u)
        if not d0<=t<=d1 or t<lo-F(1,10**10)or t>hi+F(1,10**10):outside+=1;continue
        if side(v)!=sign:wrong+=1;continue
        e=root_error(t,v,sign)
        if e is None:noRoot+=1
        else:inside.append(e[1])
    status='strict hull on selected root' if gap>0 else 'hull not strictly inside cylinder slab'
    return stop(status,signs=signs,positiveRationalWeights=sec['rational'],axisDotNonzero=bool(dot(a,D)),
      vertexError=err,clampParameters=clamp,vertexCylinderError=list(map(radius_error,verts)),
      strictMarginSquareMetres=down(gap),fullDomainMarginSquareMetres=down(globalGap),
      inIntervalChart=len(inside),maxChartErrorMetres=max(inside,default=None),
      chartOutside=outside,chartWrongRoot=wrong,chartNoRoot=noRoot,
      nativeDigest=l['nativeDigest'])


if __name__=='__main__':
    for line in Path(sys.argv[1]).open():
        print(json.dumps(check(json.loads(line)),separators=(',',':')))
