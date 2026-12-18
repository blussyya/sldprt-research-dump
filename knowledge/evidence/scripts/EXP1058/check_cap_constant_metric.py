"""Bound a constant positive planar metric from the flippable edges of each cap."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import math
import struct
import sys
import numpy as np
from scipy.optimize import linprog
from scipy.spatial import Delaunay

P=Path(__file__).resolve().parents[1]/'EXP1052'/'through-hole.json'
W={r['hash']:r for r in json.loads(P.read_bytes())['rows']}

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def coefficients(p,t):
    edges=defaultdict(list)
    for a,b,c in t:
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            edges[tuple(sorted((i,j)))].append(k)
    rows=[]
    for (a,b),v in edges.items():
        if len(v)!=2:continue
        c,d=v
        x=cross(p[b]-p[a],p[c]-p[a])
        y=cross(p[b]-p[a],p[d]-p[a])
        if x*y>=-1e-20:continue
        u=cross(p[d]-p[c],p[a]-p[c])
        v=cross(p[d]-p[c],p[b]-p[c])
        if u*v>=-1e-20:continue
        if x<0:a,b=b,a
        q=p[[a,b,c]]-p[d]
        z=[q[:,0]**2,2*q[:,0]*q[:,1],q[:,1]**2]
        co=np.array([np.linalg.det(np.column_stack((q,r))) for r in z])
        l=np.linalg.norm(co)
        if l>1e-18:rows.append(([int(a),int(b),int(c),int(d)],co/l))
    return rows

def clip(P,n,w):
    out=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        x,y=(np.dot(n,a)-w,np.dot(n,b)-w)
        if x<=0:out.append(a)
        if (x<=0)!=(y<=0):out.append(a+(b-a)*(x/(x-y)))
    return np.array(out)

def distance_to_cell(P):
    if not len(P):return None
    if len(P)>=3:
        signed=[cross(b-a,-a)for a,b in zip(P,np.roll(P,-1,axis=0))]
        if all(x>=-1e-14 for x in signed):return 0.
    closest=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        delta=b-a
        n=np.dot(delta,delta)
        t=min(1.,max(0.,-np.dot(a,delta)/n))if n>0 else 0.
        closest.append(np.linalg.norm(a+t*delta))
    return min(closest)

def feasible(rows,tol):
    P=np.array([[-0.5,-0.5],[0.5,-0.5],[0.5,0.5],[-0.5,0.5]])
    for ids,c in rows:
        P=clip(P,[c[0]-c[2],c[1]],-(c[0]+c[2])/2+tol)
        if not len(P):return dict(positive=False,diskClosest=None,cellVertices=0)
    near=distance_to_cell(P)
    return dict(positive=bool(near<0.5-1e-8),diskClosest=near,cellVertices=len(P))

def small_conflict(rows,tol):
    remaining=list(rows)
    for row in rows:
        candidate=[r for r in remaining if r is not row]
        if not feasible(candidate,tol)['cellVertices']:
            remaining=candidate
    return remaining

def caps(raw):
    n=struct.unpack_from('<I',raw,80)[0]
    assert len(raw)==84+50*n
    A=np.frombuffer(raw,dtype=np.dtype([('normal','<f4',(3,)),('tri','<f4',(3,3)),('flag','<u2')]),count=n,offset=84)['tri']
    for mode,z in enumerate([np.min(A[:,:,2]),np.max(A[:,:,2])]):
        T=A[(A[:,:,2]==z).all(axis=1),:,:2].astype(np.float64)
        if len(T)==0:continue
        p,I=np.unique(T.reshape(-1,2),axis=0,return_inverse=True)
        scale=np.max(np.ptp(p,axis=0))
        assert scale>0
        p=(p-p.mean(axis=0))/scale
        t=I.reshape(-1,3)
        s=np.array([cross(p[b]-p[a],p[c]-p[a])for a,b,c in t])
        assert (s!=0).all()
        yield mode,p,t

def study(root):
    seen=set()
    results=[]
    for p in sorted(Path(root).rglob('*.SLDPRT')):
        h=sha256(p.read_bytes()).hexdigest()
        if h not in W or h in seen:continue
        f=p.with_suffix('.STL')
        if not f.is_file():continue
        seen.add(h)
        for mode,pts,T in caps(f.read_bytes()):
            rows=coefficients(pts,T)
            iso=sum((c[0]+c[2])/2>1e-10 for _,c in rows)
            control=coefficients(pts,Delaunay(pts).simplices)
            assert max((c[0]+c[2])/2 for _,c in control)<=1e-8
            test={str(t):feasible(rows,t)for t in (1e-10,1e-8,1e-6)}
            c=feasible(control,1e-8)
            assert c['positive']
            conflict=small_conflict(rows,1e-6) if not test['1e-06']['positive'] else None
            margin=None
            if conflict is not None:
                assert 1<=len(conflict)<=3
                solution=linprog((0.,0.,1.),A_ub=[(c[0]-c[2],c[1],-1.) for _,c in conflict],
                                 b_ub=[-(c[0]+c[2])/2 for _,c in conflict],
                                 bounds=[(-0.5,0.5),(-0.5,0.5),(None,None)],method='highs')
                assert solution.success and solution.fun>1e-6
                margin=float(solution.fun)
            results.append(dict(part=h,code=W[h]['code'],upper=bool(mode),vertices=len(pts),triangles=len(T),flippable=len(rows),
                                sufficientConflictEdges=len(conflict) if conflict is not None else None,
                                conflictMinSquareViolation=margin,
                                isotropicRejects=int(iso),fit=test,control=c))
    assert seen==W.keys(), W.keys()-seen
    return results

if __name__=='__main__':
    print(json.dumps(study(sys.argv[1]),indent=1))
