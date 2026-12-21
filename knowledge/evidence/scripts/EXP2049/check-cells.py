from collections import Counter
from fractions import Fraction as F
from functools import cache
from hashlib import sha256
import json
import struct
import sys


def floats(q):
    b=bytes.fromhex(q);assert len(b)%8==0
    return tuple(F(x) for x in struct.unpack('>'+str(len(b)//8)+'d',b))


def sub(u,v):
    return tuple(a-b for a,b in zip(u,v))


def dot(u,v):
    return sum(a*b for a,b in zip(u,v))


def cross(u,v):
    return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])


def unpack(axis):
    q=axis
    d,n,i=q['degree'],q['vertices'],q['cell']
    k=floats(q['full'][2])[:q['knots']]; m=q['mult'][:q['knots']]
    assert k==tuple(sorted(set(k))) and m[0]==m[-1]==d+1
    U=tuple(v for v,a in zip(k,m) for _ in range(a))
    assert len(U)==n+d+1 and d<=i<n and U[i]<U[i+1]
    return U,d,n,i,floats(q['original']),floats(q['extended'])


def bs_basis(U,d,i,x):
    @cache
    def val(k,j):
        if not j:
            return F(k==i)
        w0=U[k+j]-U[k]; w1=U[k+j+1]-U[k+1]
        return ((x-U[k])*val(k,j-1)/w0 if w0 else 0)+((U[k+j+1]-x)*val(k+1,j-1)/w1 if w1 else 0)
    f=[]; deriv=[]
    for k in range(i-d,i+1):
        f.append(val(k,d))
        w0=U[k+d]-U[k];w1=U[k+d+1]-U[k+1]
        deriv.append((d*val(k,d-1)/w0 if w0 else 0)-(d*val(k+1,d-1)/w1 if w1 else 0))
    assert sum(f)==1 and sum(deriv)==0
    return f,deriv


def deboor(U,d,i,x,P):
    cp=list(P);assert len(cp)==d+1
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            l=i-d+j
            a=(x-U[l])/(U[l+d-r+1]-U[l])
            cp[j]=tuple((1-a)*u+a*v for u,v in zip(cp[j-1],cp[j]))
    return cp[d]


def handle(r):
    assert r['dim']==3 and not r['rat']
    dim=r['dim']
    U,p,nu,ui,Uorig,Uext=unpack(r['axes'][0])
    V,q,nv,vi,Vorig,Vext=unpack(r['axes'][1])
    data=floats(r['controls'][2]); assert len(data)==dim*nu*nv
    net=[data[i:i+dim] for i in range(0,len(data),dim)]
    live=[[net[u*nv+v] for v in range(vi-q,vi+1)] for u in range(ui-p,ui+1)]
    head=live[0][0]; samples=[x for row in live for x in row]
    D=next(v for x in samples if any(v:=sub(x,head)))
    normal=next(v for x in samples if any(v:=cross(D,sub(x,head))))
    assert all(dot(normal,sub(x,head))==0 for x in samples)

    def weighted(A,B):
        return tuple(sum(a*b*row[i][j] for a,row in zip(A,live) for i,b in enumerate(B)) for j in range(3))

    out=[]; checks=0
    for t in (F(1,4),F(1,2),F(3,4)):
        u=U[ui]+t*(U[ui+1]-U[ui]);v=V[vi]+(1-t)*(V[vi+1]-V[vi])
        Bu,Du=bs_basis(U,p,ui,u); Bv,Dv=bs_basis(V,q,vi,v)
        P=weighted(Bu,Bv)
        assert all(w>=0 for w in Bu+Bv)
        assert P==deboor(U,p,ui,u,[deboor(V,q,vi,v,row) for row in live])
        assert dot(normal,sub(P,head))==0
        N=cross(weighted(Du,Bv),weighted(Bu,Dv));out.append(any(N))
        assert cross(N,normal)==(0,0,0)
        checks+=1
    def eval_branch(ui,u,v):
        Bu,Du=bs_basis(U,p,ui,u); Bv,Dv=bs_basis(V,q,vi,v)
        panel=[[net[i*nv+j] for j in range(vi-q,vi+1)] for i in range(ui-p,ui+1)]
        def mix(a,b):
            return tuple(sum(x*y*row[k][j] for x,row in zip(a,panel) for k,y in enumerate(b))for j in range(3))
        return mix(Bu,Bv),mix(Du,Bv),mix(Bu,Dv)

    if U[ui+1]==Uorig[0]:
        side='lower'; boundary=U[ui+1]
        adj=next(i for i in range(ui+1,nu) if U[i]<U[i+1]);assert U[adj]==boundary
    elif U[ui]==Uorig[1]:
        side='upper'; boundary=U[ui]
        adj=next(i for i in range(ui-1,p-1,-1) if U[i]<U[i+1]);assert U[adj+1]==boundary
    else:
        raise AssertionError('no literal original-U contact')
    assert Uorig[0]<=U[adj]<U[adj+1]<=Uorig[1] and Vorig[0]<=V[vi]<V[vi+1]<=Vorig[1]
    continuity=Counter()
    for j in range(1,q+2):
        v=V[vi]+F(j,q+2)*(V[vi+1]-V[vi])
        a,da,_=eval_branch(ui,boundary,v); b,db,_=eval_branch(adj,boundary,v)
        continuity['sameBoundaryPosition']+=a==b
        continuity['sameBoundaryTangent']+=da==db
        ext_line=True;orig_tangent=True
        for i in range(1,p+2):
            u=U[ui]+F(i,p+2)*(U[ui+1]-U[ui]); g,_,_=eval_branch(ui,u,v)
            ext_line &= all(x==y+(u-boundary)*z for x,y,z in zip(g,a,da))
            orig_tangent &= all(x==y+(u-boundary)*z for x,y,z in zip(g,b,db))
        continuity['linearExtension']+=ext_line
        continuity['originalTangentExtension']+=orig_tangent
    assert q==1
    for j in range(1,4):
        v=V[vi]+F(j,4)*(V[vi+1]-V[vi])
        _,du,dv=eval_branch(ui,boundary,v); _,bu,bv=eval_branch(adj,boundary,v)
        A=cross(du,dv);B=cross(bu,bv)
        continuity['bothBoundaryRegular']+=any(A) and any(B)
        continuity['differentTangentPlane']+=bool(any(cross(A,B)))
    continuation=dict(continuity,samplesV=q+1,samplesU=p+1,tangentPlaneSamples=3,side=side,adjacentU=adj)

    return dict(face=r['face'],rawFace=r['localFace'],body=r['body'],rawBody=r['rawBody'],
        surface=r['surface'],nurbs=r['nurbs'],config=0,frame=r['frame'],stream=r['stream'],
        frameHash=r['frameHash'],streamHash=r['streamHash'],
        cells=[ui,vi],vertexCount=[nu,nv],degrees=[p,q],controlsSpan=r['controls'][:2],
        uKnotsSpan=r['axes'][0]['full'][:2],vKnotsSpan=r['axes'][1]['full'][:2],
        exactInteriorChecks=checks,regular=out,
        continuation=continuation,inOriginal=Uorig[0]<=U[ui]<U[ui+1]<=Uorig[1] and Vorig[0]<=V[vi]<V[vi+1]<=Vorig[1],
        inExtended=Uext[0]<=U[ui]<U[ui+1]<=Uext[1] and Vext[0]<=V[vi]<V[vi+1]<=Vext[1])


items=json.load(sys.stdin)
out=[handle(q) for q in items]
assert len(out)==22 and len({r['face'] for r in out})==15
print(json.dumps(out,separators=(',',':'),sort_keys=True))
