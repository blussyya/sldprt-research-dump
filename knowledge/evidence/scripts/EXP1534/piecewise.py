"""Test exact tensor brackets with occupied knots on both axes."""
from collections import Counter
import json
from pathlib import Path
import sys

from tensor import F,V,comb,nextafter,plus,mul,ev,restrict,tr,crop,numerator,sgn
BISECTIONS=int(sys.argv[3]) if len(sys.argv)>3 else 64
assert BISECTIONS>=64
def direction(g):
    changes=[y-x for a,b in zip(g,g[1:])for x,y in zip(a,b)]
    if changes and min(changes)>0:return 1
    if changes and max(changes)<0:return -1
    return 0

def levels(u,p,a,b):
    out=[a,*sorted({x for x in u if a<x<b}),b]
    if any(u.count(x)>p for x in out[1:-1]):return []
    return out

def immersion(M):
    assert all(x[3]==1 for row in M for x in row)
    p,q=len(M)-1,len(M[0])-1
    U=[[V.sub(M[i+1][j][:3],M[i][j][:3])for j in range(q+1)]for i in range(p)]
    W=[[V.sub(M[i][j+1][:3],M[i][j][:3])for j in range(q)]for i in range(p+1)]
    G=[[[F(0) for _ in range(3)]for _ in range(2*q)]for _ in range(2*p)]
    for i in range(p):
        for j in range(q+1):
            for x in range(p+1):
                for y in range(q):
                    w=F(comb(p-1,i)*comb(p,x)*comb(q,j)*comb(q-1,y),
                        comb(2*p-1,i+x)*comb(2*q-1,j+y))
                    G[i+x][j+y]=plus(G[i+x][j+y],mul(V.cross(U[i][j],W[x][y]),w))
    for axis in range(3):
        C=[x[axis]for row in G for x in row]
        if min(C)>0:return axis+1
        if max(C)<0:return -(axis+1)
    return 0

def outside_float(a,b):
    return [max(0.0,nextafter(float(a),-float('inf'))),nextafter(float(b),float('inf'))]

def radial_evidence(P,O,axis,radius):
    d=V.sub(list(map(F,P)),O)
    q=V.sq(V.cross(d,axis))/V.sq(axis)
    s=sgn(q-radius*radius)
    lo,hi=V.root_bounds(q)
    if not s:return dict(sign=0,interval=[0.0,0.0])
    return dict(sign=s,interval=outside_float(max(F(0),lo-radius,radius-hi),max(abs(lo-radius),abs(hi-radius))))

def distance_evidence(a,b):
    q=V.sq(V.sub(list(map(F,a)),list(map(F,b))))
    return outside_float(*V.root_bounds(q)) if q else [0.0,0.0]

def check_piecewise(r):
    raw=r['raw'];p=raw['degree'];dim=raw['dim'];nu,nv=raw['nu'],raw['nv']
    H0=list(map(F,raw['H']))
    H=[[H0[(i*nv+j)*dim:(i*nv+j+1)*dim]+([]if dim==4 else[F(1)])
        for j in range(nv)]for i in range(nu)]
    assert all(h[3]>0 for q in H for h in q)
    U=[[F(k)for k,m in zip(a,b)for _ in range(m)]for a,b in zip(raw['knots'],raw['mult'])]
    assert all(len(u)==n+d+1 for u,n,d in zip(U,(nu,nv),p))
    domains=[(u[d],u[n])for u,n,d in zip(U,(nu,nv),p)]
    S=[];changed=[]
    for i,uv in enumerate(r['seeds']):
        q=[]
        for j,t in enumerate(uv):
            x=F(t);a,b=domains[j];y=min(b,max(a,x));q.append(y)
            if y!=x:changed.append([i,j,str(x-y)])
        S.append(q)
    anchor=dict(h=r['h'],edge=r['edge'],code=r['code'],config=r['config'],changedSeeds=changed)
    if not changed:return None
    O,ax=list(map(F,raw['O'])),list(map(F,raw['A']));rad=F(raw['R'])
    assert rad>0 and V.sq(ax)>0
    status=Counter()
    for fixed in (0,1):
        free=1-fixed
        f0,f1=sorted(s[free]for s in S)
        ycuts=levels(U[free],p[free],f0,f1)
        if len(ycuts)<2 or f0==f1:continue
        x0,x1=sorted(s[fixed]for s in S)
        a,b=domains[fixed]
        for frac in map(F,('0.0001','0.001','0.01','0.05','0.25','1')):
            lo=max(a,x0-frac*(b-a));hi=min(b,x1+frac*(b-a))
            xcuts=levels(U[fixed],p[fixed],lo,hi)
            if len(xcuts)<2 or lo>=hi:continue
            cells=[];s=None;fail=None
            for y0,y1 in zip(ycuts,ycuts[1:]):
                group=[]
                for l,h in zip(xcuts,xcuts[1:]):
                    xy=(l,h,y0,y1)if fixed==0 else(y0,y1,l,h)
                    M=crop(H,U,p,*xy)
                    if M is None:
                        fail='crop';break
                    if fixed==1:M=tr(M)
                    first=numerator([M[0]],O,ax,rad)[0]
                    last=numerator([M[-1]],O,ax,rad)[0]
                    if l==lo:
                        sign=1 if max(first)<0 else -1 if min(first)>0 else 0
                        if sign==0 or (s is not None and s!=sign):
                            fail='lower face sign';break
                        s=sign
                    if h==hi and not all(s*v>0 for v in last):
                        fail='upper face sign';break
                    G=numerator(M,O,ax,rad)
                    if direction(G)!=s:
                        fail='monotonicity';break
                    group.append((l,h,M,G))
                if fail:break
                cells.append((y0,y1,group))
            if fail:
                status[fail]+=1
                continue
            def solved(y,pt):
                y0,y1,group=next(z for z in cells if z[0]<=y<=z[1])
                t=(y-y0)/(y1-y0);hits=[]
                for l,h,M,G in group:
                    line=[ev([[v]for v in rr],t)[0]*s for rr in G]
                    if line[0]<=0<=line[-1]:
                        if line[0]==0:left=right=F(0)
                        elif line[-1]==0:left=right=F(1)
                        else:
                            left,right=F(0),F(1)
                            for _ in range(BISECTIONS):
                                mid=(left+right)/2;e=ev([[q]for q in line],mid)[0]
                                if e==0:left=right=mid;break
                                if e<0:left=mid
                                else:right=mid
                        z=[ev(q,t)for q in M]
                        local=[ev(z,left)]if left==right else restrict(z,left,right)
                        err=max(V.sq(V.sub(mul(q[:3],1/q[3]),list(map(F,pt))))for q in local)
                        hits.append(nextafter(float(V.root_bounds(err)[1]),float('inf')))
                assert 0<len(hits)<=2
                return max(hits)
            regular=[immersion(M)for y0,y1,group in cells for l,h,M,G in group]
            orientation=r['orient']; ordered=orientation['ordered']
            assert ordered in (['B_SURFACE','CYLINDER'],['CYLINDER','B_SURFACE'])
            order=1 if ordered[0]=='B_SURFACE' else -1
            assert orientation['owned'] and (orientation['edgeSense']==1)==orientation['readerSameSense']
            assert fixed==0
            sense=order*orientation['surfaceSense'][0]*orientation['surfaceSense'][1]*orientation['edgeSense']*s
            orientationOK=all(regular) and sense==(1 if S[1][free]>S[0][free] else -1)
            ends=[solved(uv[free],v)for uv,v in zip(S,r['vertices'])]
            sample=[solved(F(uv[free]),pt)for uv,pt in r['chart'] if f0<=F(uv[free])<=f1]
            return dict(anchor,status='local piecewise root box',fixed=fixed,xCells=len(xcuts)-1,yCells=len(ycuts)-1,
                orderedEndpointUpperMetres=ends,chartInside=len(sample),chartOutside=len(r['chart'])-len(sample),
                chartUpperMetres=max(sample,default=None),
                regularCells=sum(bool(t)for t in regular),orientationOK=orientationOK,
                reversedOrientationOK=all(regular) and -sense==(1 if S[1][free]>S[0][free] else -1),
                storedVertexCylinder=[radial_evidence(v,O,ax,rad)for v in r['vertices']],
                storedTrimCylinder=[radial_evidence(v,O,ax,rad)for v in r['rawTrimXYZ']],
                storedTrimToVertex=[distance_evidence(a,b)for a,b in zip(r['rawTrimXYZ'],r['vertices'])],
                savedTolerances=r['savedTolerances'],
                sourceOrientation=orientation,boxDirection=s,failedProposals=dict(status))
    return dict(anchor,status='no guarded piecewise bracket',failedProposals=dict(status))

def run():
    rows=[q for line in Path(sys.argv[2]).read_text().splitlines() if (q:=check_piecewise(json.loads(line)))]
    assert len(rows)==7
    print(json.dumps(rows,separators=(',',':')))

run()
