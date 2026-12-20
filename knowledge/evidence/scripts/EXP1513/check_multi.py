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

def check(row):
    keep={k:row[k]for k in ('h','group','edge','curve','code','config')}
    def stop(status,**kw):return {**keep,'status':status,**kw}
    if 'refusal'in row:return stop(row['refusal'])
    r=row['raw'];p=r['degree'];dim=r['dim'];nu,nv=r['nu'],r['nv']
    H=list(map(F,r['H']))
    if len(H)!=nu*nv*dim or dim!=(4 if r['rat']else 3):return stop('unsupported control layout')
    H=[[H[(i*nv+j)*dim:(i*nv+j+1)*dim]+([]if dim==4 else[F(1)]) for j in range(nv)]for i in range(nu)]
    if any(x[3]<=0 for row0 in H for x in row0):return stop('nonpositive control weight')
    try:U=[[F(k)for k,m in zip(x,y)for _ in range(m)]for x,y in zip(r['knots'],r['mult'])]
    except (ValueError,TypeError):return stop('invalid knot values')
    if any(len(u)!=n+d+1 or u!=sorted(u) for u,n,d in zip(U,(nu,nv),p)):return stop('bad knot count or order')
    domains=[(u[d],u[n])for u,n,d in zip(U,(nu,nv),p)]
    S=[[F(t)for t in ss]for ss in row['seeds']]
    if any(not lo<=s[i]<=hi for i,(lo,hi)in enumerate(domains)for s in S):return stop('vertex seed outside knot domain')
    windows=[]
    for i,u in enumerate(U):
        x=sorted(set(u))
        lo,hi=sorted(s[i]for s in S)
        win=next(((a,b)for a,b in zip(x,x[1:])if a<=lo<=hi<=b and domains[i][0]<=a<b<=domains[i][1]),None)
        windows.append(win)
    if all(w is not None for w in windows):return stop('single-cell scope handled separately')
    O,ax=list(map(F,r['O'])),list(map(F,r['A']));rad=F(r['R'])
    if V.sq(ax)==0 or rad<=0:return stop('invalid cylinder')
    digest=hashlib.sha256(json.dumps([r,row['vertices']]).encode()).hexdigest()
    attempts=0
    for fixed in (0,1):
        free=1-fixed
        f0,f1=sorted(s[free]for s in S)
        if f0==f1 or windows[fixed]is None:continue
        cuts=[f0,*sorted({u for u in U[free]if f0<u<f1}),f1]
        if any(U[free].count(u)>p[free]for u in cuts[1:-1]):continue
        x0,x1=sorted(s[fixed]for s in S)
        w0,w1=windows[fixed]
        for frac in map(F,('0.0001','0.001','0.01','0.05','0.25','1')):
            lo=max(w0,x0-frac*(w1-w0));hi=min(w1,x1+frac*(w1-w0))
            if lo==hi:continue
            cells=[];attempts+=1
            for y0,y1 in zip(cuts,cuts[1:]):
                xy=(lo,hi,y0,y1)if fixed==0 else(y0,y1,lo,hi)
                M=crop(H,U,p,*xy)
                if M is None:break
                if fixed==1:M=tr(M)
                low=numerator([M[0]],O,ax,rad)[0]
                high=numerator([M[-1]],O,ax,rad)[0]
                if not(max(low)<0<min(high) or max(high)<0<min(low)):break
                G=numerator(M,O,ax,rad)
                sgn=cert(G)
                if not sgn or (cells and cells[-1][4]!=sgn):break
                cells.append((y0,y1,M,G,sgn))
            if len(cells)!=len(cuts)-1:continue
            def solve(y,p):
                y0,y1,M,G,sgn=next(t for t in cells if t[0]<=y<=t[1])
                t=(y-y0)/(y1-y0)
                line=[ev([[v]for v in rr1],t)[0]for rr1 in G]
                left,right=F(0),F(1)
                for _ in range(64):
                    mid=(left+right)/2
                    d=ev([[v]for v in line],mid)[0]*sgn
                    if d==0:left=right=mid;break
                    if d<0:left=mid
                    else:right=mid
                Hline=[ev(z,t)for z in M]
                cand=[ev(Hline,left)]if left==right else restrict(Hline,left,right)
                vertex=list(map(F,p))
                err=max(V.sq(V.sub(mul(cp[:3],1/cp[3]),vertex))for cp in cand)
                return nextafter(float(V.root_bounds(err)[1]),float('inf'))
            endpoints=[solve(seed[free],v) for seed,v in zip(S,row['vertices'])]
            errors=[];outside=0
            for uv,pt in row['chart']:
                y=F(uv[free])
                if f0<=y<=f1:
                    errors.append(solve(y,pt))
                else:outside+=1
            return stop('whole shared multi-cell root box',fixed=fixed,cells=len(cells),box=[str(x)for x in (lo,hi,f0,f1)],
                orderedEndpointUpperMetres=endpoints,chartInside=len(errors),chartOutside=outside,
                chartMaxDistanceMetres=max(errors,default=None),chartOver1Nm=sum(x>1e-9 for x in errors),
                derivativeSign=cells[0][4],attempts=attempts,rawDigest=digest)
    return stop('no strict Bernstein bracket in tested rectangles',attempts=attempts,rawDigest=digest)

rows=[check(json.loads(l))for l in Path(sys.argv[2]).open()]
assert len(rows)==53
print(json.dumps(rows,separators=(',',':')))
