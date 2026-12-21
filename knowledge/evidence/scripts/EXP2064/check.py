from pathlib import Path
from collections import Counter
import sys,json
src=Path(sys.argv[1]).read_text()
exec(src[:src.index('def examine')])
def coprime(a,b):
    p=65537
    def red(v):
        return [z.numerator*pow(z.denominator,-1,p)%p for z in v]
    A,B=red(a),red(b)
    if not A[-1] or not B[-1]:return None
    while B:
        r=A[:]
        while len(r)>=len(B):
            q=r[-1]*pow(B[-1],-1,p)%p
            j=len(r)-len(B)
            for i,x in enumerate(B):r[j+i]=(r[j+i]-q*x)%p
            while r and not r[-1]:r.pop()
        A,B=B,r
    return len(A)-1

records=json.load(sys.stdin)
assert len(records)==3
h=records[0]['h']
inventory=json.loads(Path(sys.argv[2]).read_text())
assert all(h!=z['fileSHA256'] for k in ['solids','sheets','additionalSourceCases'] for z in inventory[k])
def bin(v):
    if not v:return None
    v=abs(v);n,d=v.numerator,v.denominator
    k=n.bit_length()-d.bit_length()
    if v<F(2)**k:k-=1
    return [k,k+1]
def pw(B):
    d=len(B)-1
    return [comb(d,i)*sum((-1)**(i-j)*comb(i,j)*B[j] for j in range(i+1)) for i in range(d+1)]
def pv(B,t):
    return sum(x*t**k for k,x in enumerate(B))
def sgn(v):return (v>0)-(v<0)
rows=[]
for r in records:
    assert r['h']==h and r['group']=='original' and r['status']=='bound 3D B_CURVE' and r['depth']==0 and r['params'] is None
    assert r['topology']=='two distinct vertices' and [x['type'] for x in r['fs']]==['CYLINDER']*2
    c=r['c'];n=c['nc'];d=c['degree'];j=c['dim']
    assert not c['periodic'] and not c['closed'] and j==(4 if c['rat'] else 3)
    K=[F(v) for v,m in zip(c['knots'],c['mult']) for _ in range(m)]
    C=[vr(c['xyz'][i:i+j]) for i in range(0,n*j,j)]
    if j==3:C=[q+[F(1)] for q in C]
    assert len(K)==n+d+1 and K==sorted(K) and len(C)==n and all(x[3]>0 for x in C)
    assert K[:d+1]==[K[d]]*(d+1) and K[-d-1:]==[K[n]]*(d+1) and K[d]<K[n]
    ends=[project(C[0]),project(C[-1])]
    if not r['sense']:ends.reverse()
    vv=list(map(vr,r['vr']))
    result=[]; polynomials=[]
    for a in r['fs']:
        N,O,R=vr(a['signature']['a']),vr(a['signature']['p']),F(a['signature']['r'])
        NN=dot(N,N);assert NN>0 and R>0
        def residual(q):
            p=sub(q[:3],sc(O,q[3])); c=cross(p,N)
            w=dot(c,c)-R*R*NN*q[3]**2
            assert w==dot(p,p)*NN-dot(p,N)**2-R*R*NN*q[3]**2
            return w
        vres=[residual(v+[F(1)])/NN for v in vv]
        cells=[]; pp=[]
        for k in range(d,n):
            lo,hi=K[k:k+2]
            if lo==hi:continue
            Q=bezier(lo,hi,k,d,K,C)
            assert all(q[3]>0 for q in Q)
            Z=[cross(sub(q[:3],sc(O,q[3])),N) for q in Q]
            W=[q[3] for q in Q]
            BB=[sum(z)-R*R*NN*w for z,w in zip(zip(*(product(t,t) for t in zip(*Z))),product(W,W))]
            P=pw(BB)
            for i in range(2*d+1):
                t=F(i,2*d)
                assert pv(P,t)==residual(de_boor(lo+(hi-lo)*t,k,d,K,C))
            deg=max((i for i,v in enumerate(P) if v),default=-1)
            assert deg>=0
            pp.append(P)
            lim=None
            if all(x>0 for x in BB) or all(x<0 for x in BB):
                Qww=product(W,W)
                lo0=min(abs(x)/y/NN for x,y in zip(BB,Qww))
                hi0=max(abs(x)/y/NN for x,y in zip(BB,Qww))
                lim=[bin(lo0)[0],bin(hi0)[1]]
            cells.append(dict(k=k,degree=deg,coeffSigns=list(map(sgn,BB)),wholeAbsSquaredRadialResidualMetres2Power=lim))
        polynomials.append(pp)
        result.append(dict(surface=a['surface'],face=a['face'],fin=a['fin'],
                      actualFINResiduals=[dict(sign=sgn(v),absSquaredRadialResidualMetres2Power=bin(v)) for v in vres],cells=cells))
    joint=[coprime(a,b) for a,b in zip(*polynomials,strict=True)]
    rows.append(dict(mod65537JointGcdDegrees=joint,edge=r['edge'],basis=r['basis'],degree=d,rational=c['rat'],actualFINEqualsOrderedBasisEnds=[a==b for a,b in zip(vv,ends)],sides=result))
print(json.dumps(dict(h=h,config=records[0]['config'],code=records[0]['code'],rows=rows),separators=(',',':')))
