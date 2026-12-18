"""Test one weight per boundary loop against measured cap diagonals."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,math,sys
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP1058'))
from check_cap_constant_metric import coefficients,caps,W,cross

def loops(T,p):
    counts=Counter()
    for a,b,c in T:
        for x,y in [(a,b),(b,c),(c,a)]:
            counts[tuple(sorted((int(x),int(y))))]+=1
    adj=defaultdict(list)
    for (a,b),n in counts.items():
        if n==1:
            adj[a].append(b);adj[b].append(a)
    assert all(len(e)==2 for e in adj.values())
    seen=set();runs=[]
    for a in sorted(adj):
        if a in seen:continue
        t=a;prior=None;run=[]
        while t not in seen:
            seen.add(t);run.append(t)
            x,y=adj[t]
            prior,t=t,(x if x!=prior else y)
        assert t==a
        runs.append(run)
    assert len(seen)==len(p) and len(runs)in (2,3)
    runs.sort(key=lambda g:-abs(sum(cross(p[i],p[j])for i,j in zip(g,g[1:]+g[:1]))))
    assert len(runs[0])==4 and all(len(g)>4 for g in runs[1:])
    return runs

def globalPower(p,T):
    rows,cols,values,b=[],[],[],[]
    n=len(p)
    lifted=(p*p).sum(axis=1)
    for a,b0,c in T:
        if cross(p[b0]-p[a],p[c]-p[a])<0:a,b0=b0,a
        Q0=np.column_stack((p[[a,b0,c]],np.ones(3)))
        weights=np.linalg.inv(Q0.T)@np.vstack((p.T,np.ones(n)))
        for i in range(n):
            if i in (a,b0,c):continue
            w=weights[:,i]
            norm=math.hypot(*w,1.)
            j=len(b)
            b.append((lifted[i]-w@lifted[[a,b0,c]])/norm)
            for k,v in zip((a,b0,c,i,n),(w[0],w[1],w[2],-1.,-norm)):
                if k:
                    rows.append(j);cols.append(k-1);values.append(-v/norm if k<n else -1.)
    A=csr_matrix((values,(rows,cols)),shape=(len(b),n))
    res=linprog([0.]*(n-1)+[1.],A_ub=A,b_ub=b,bounds=[(None,None)]*(n-1)+[(-1.,None)],method='highs')
    assert res.success
    return len(b),res.fun

def study(p,T):
    L=loops(T,p)
    kind={v:j for j,run in enumerate(L) for v in run}
    coeff=coefficients(p,T)
    R=dict(loops=len(L),eligible=len(coeff))
    for degree in ('loop','point'):
        n=(len(L)-1)if degree=='loop' else len(p)-1
        W=np.zeros((len(coeff),n))
        for j,((a,b,c,d),num)in enumerate(coeff):
            q=p[[a,b,c]]-p[d]
            t0=cross(q[1],q[2]);t1=-cross(q[0],q[2]);t2=cross(q[0],q[1]);t3=-t0-t1-t2
            raw=np.array([sum(v*r for v,r in zip((t0,t1,t2),np.array([q[:,0]**2,2*q[:,0]*q[:,1],q[:,1]**2]).T))])[0]
            scale=np.linalg.norm(raw)
            assert np.max(abs(raw/scale-num))<1e-8
            for i,t in zip((a,b,c,d),(t0,t1,t2,t3)):
                col=kind[i] if degree=='loop'else i
                if col:W[j,col-1] -= t/scale
        for free in (False,True):
            A=[];b=[]
            for j,(_,v)in enumerate(coeff):
                bu=-(v[0]+v[2])/2
                Q=[v[0]-v[2],v[1]] if free else []
                A.append([*Q,*W[j],-1.]);b.append(bu)
            M=[(-.5,.5)]*2 if free else []
            m=linprog([0.]*(len(M)+n)+[1.],A_ub=A,b_ub=b,bounds=M+[(None,None)]*n+[(-1.,None)],method='highs')
            assert m.success
            r=degree+('MetricSquare'if free else 'Isotropic')
            R[r+'MinSlack']=m.fun
            if free:R[r+'MetricInDisk']=bool(np.linalg.norm(m.x[:2])<.5)if m.fun<=1e-6 else None
    R["globalConstraints"],R["globalPointMinSlack"]=globalPower(p,T)
    return R

rows=[]
pairs=[]
seen=set()
for f in sorted(Path(sys.argv[1]).rglob('*.SLDPRT')):
    h=sha256(f.read_bytes()).hexdigest()
    if h in seen or h not in W:continue
    target=f.with_suffix('.STL')
    if not target.is_file():continue
    seen.add(h)
    at=list(caps(target.read_bytes()))
    if len(at)==2:
        (_,p,T),(_,q,U)=at
        assert np.array_equal(p,q)
        a={tuple(sorted(f))for f in T}
        b={tuple(sorted(f))for f in U}
        pairs.append(dict(file=h,sameXY=True,symmetricTriangleDifference=len(a^b)))
    for upper,p,T in at:
        rows.append(dict(file=h,code=W[h]['code'],upper=bool(upper),**study(p,T)))
assert seen==W.keys()
print(json.dumps(dict(caps=rows,pairs=pairs),indent=1))
