"""Bound first plane–torus mergers without snapping stored EDGE vertices."""
import importlib.util
from fractions import Fraction as F
from collections import Counter
from pathlib import Path
import json
import sys

source=Path(sys.argv[1]).read_text()
exec(source[:source.index('def audit(row):')])
def audit(r):
    v=r['raw'];T,a,P,n=map(raw,(v['center'],v['torusAxis'],v['planePoint'],v['planeNormal']))
    R,rr=F(v['R']),F(v['r']);aa=dot(a,a);nn=dot(n,n);na=dot(n,a);D=dot(sub(P,T),n);B2=na*na/aa
    def point(p):
        x=sub(raw(p),T);xa=dot(x,a);q=sub(x,mul(a,xa/aa));Q=dot(q,q);N=dot(n,q)
        if not Q:return None
        part=(rr*rr-R*R)*N*N/Q+rr*rr*B2-D*D
        return (q,Q,N,algebraic_sign(2*D*R*N,part,Q),algebraic_sign(N*xa-na*Q,na*R,Q))
    endpoints=[point(p)for p in v['vertices']]
    base={k:r[k]for k in ('h','group','edge','code','curve','rawDigest','tolerances','direct')}
    def stop(s,**kw):return {**base,'status':s,**kw}
    if not all(endpoints):return stop('singular endpoint')
    ss=[x[3]for x in endpoints]
    base.update(discriminant=ss,branch=[x[4]for x in endpoints])
    if sorted(ss)!=[-1,1]:return stop('no strictly feasible opposite endpoint')
    i=ss.index(1);j=1-i;q,Q,N,_,br=endpoints[i]
    if not br:return stop('zero branch at feasible vertex')
    np=sub(n,mul(a,na/aa));M=dot(np,np)
    v0=(rr*rr-R*R)*M+rr*rr*B2-D*D
    extrema=[algebraic_sign(v0,2*D*R*s,M)for s in (1,-1)]
    if 0 in extrema or extrema==[1,1]:return stop('no simple turn',extrema=extrema)
    ori=(1 if v['torusSlot']==0 else -1)*(1 if v['edgeSense'] else -1)
    for k in v['supports']:ori*=(-1 if k=='-'else 1)
    direction=ori*br*(1 if i==0 else -1)
    quad=sign(dot(cross(np,q),a))
    if extrema==[-1,-1]and not quad:return stop('unknown monotone half-window')
    aa0=R*R-rr*rr;k=D*R;disc=k*k+aa0*(rr*rr*B2-D*D)
    if disc<=0:return stop('no simple quadratic root')
    turn_high=(-quad*direction>0)if extrema==[-1,-1]else extrema[0]<0
    U=root_bounds(disc)
    ext=[divide(iv(x),root_bounds(M))for x in np]
    Y=[divide(iv(x),root_bounds(aa*M))for x in cross(a,np)]
    def merger(upper,direction):
        g=U if upper else neg(U);A=divide(plus(iv(k),g),iv(aa0));B=divide(iv(na),root_bounds(aa))
        cosine=divide(A,root_bounds(M)); sine=sqrt_iv(minus(iv(1),squared(cosine)))
        st=quad if extrema==[-1,-1]else direction*(-1 if upper else 1)
        ray=[plus(times(x,cosine),times(iv(st),times(z,sine)))for x,z in zip(ext,Y)]
        n2=plus(squared(A),squared(B));k0=minus(iv(D),times(iv(R),A))
        rho=plus(iv(R),divide(times(A,k0),n2));zz=divide(times(B,k0),n2)
        model=[plus(iv(c),plus(times(u,rho),times(divide(iv(w),root_bounds(aa)),zz)))for c,u,w in zip(T,ray,a)]
        return A,st,ray,model
    A,st,ray,m=merger(turn_high,direction)
    _,_,_,rev=merger(not turn_high if extrema==[-1,-1]else turn_high,-direction)
    def dist(w,p):
        er=sqrt_iv(isum(squared(minus(x,iv(y)))for x,y in zip(w,raw(p))))
        return [outward(er[0],-1),outward(er[1],1)]
    rho=root_bounds(Q);av=divide(iv(N),rho);B=divide(iv(na),root_bounds(aa));n2=plus(squared(av),squared(B))
    d=minus(times(iv(rr*rr),n2),squared(minus(iv(D),times(iv(R),av))))
    gv=times(iv(br),sqrt_iv(d));k0=minus(iv(D),times(iv(R),av))
    x=plus(iv(R),divide(minus(times(av,k0),times(B,gv)),n2));z=divide(plus(times(B,k0),times(av,gv)),n2)
    start=[plus(iv(c),plus(times(divide(iv(u),rho),x),times(divide(iv(w),root_bounds(aa)),z)))for c,u,w in zip(T,q,a)]
    lim=[]
    for p in r['limits']:
        if p is None or p['type']!='T'or p['point'] is None:continue
        lim.append(dict(slot=p['slot'],mergerDistanceMetres=dist(m,p['point']),oppositeMergerDistanceMetres=dist(rev,p['point'])))
    # Keep the CHART witness on the chosen signed wing separate from the basis.
    def det_i(x,y):
        q=[minus(times(x[(k+1)%3],y[(k+2)%3]),times(x[(k+2)%3],y[(k+1)%3]))for k in range(3)]
        return isum(times(v,iv(w))for v,w in zip(q,a))
    def half(e,t):
        z=times(iv(direction),det_i(e,t))
        return 0 if z[0]>0 else 1 if z[1]<0 else None
    chart=Counter();max_chart_support=F(0)
    for pp in r['chart']:
        w=point(pp)
        r0=sub(raw(pp),T);zz=dot(r0,a);rx=sub(r0,mul(a,zz/aa));rq=dot(rx,rx)
        torus=minus(sqrt_iv(plus(squared(minus(root_bounds(rq),iv(R))),iv(zz*zz/aa))),iv(rr))
        plane=divide(iv(dot(sub(raw(pp),P),n)),root_bounds(nn))
        max_chart_support=max(max_chart_support,*(abs(x)for x in torus+plane))
        if w is None or w[4]==0:chart['uncertain']+=1;continue
        if w[4]!=br:chart['other branch']+=1;continue
        e=list(map(iv,q));z=list(map(iv,w[0]));d0,d1=half(e,z),half(e,ray)
        if d0 is None or d1 is None:chart['uncertain']+=1;continue
        if d0!=d1:inside=d0<d1
        else:
            k=times(iv(direction),det_i(z,ray))
            if k[0]>0:inside=True
            elif k[1]<0:inside=False
            else:chart['uncertain']+=1;continue
        chart['inside terminal wing' if inside else 'outside terminal wing']+=1
        if inside and w[3]<0:chart['inside negative discriminant']+=1
    return stop('analytic terminal wing; stored EDGE refused',extrema=extrema,feasibleIndex=i,
       vertexProjectionErrorMetres=dist(start,v['vertices'][i]),
       offVertexMergerDistanceMetres=dist(m,v['vertices'][j]),reverseOffVertexDistanceMetres=dist(rev,v['vertices'][j]),
       Tlimits=lim,limitTypes=[p['type']if p else None for p in r['limits']],chart=chart,chartSupportUpperMetres=outward(max_chart_support,1),mergerSign=st)
rows=[audit(json.loads(l))for l in Path(sys.argv[2]).open()]
assert len(rows)==131
print(json.dumps(rows,separators=(',',':')))
