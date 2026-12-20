"""Test literal spherical and ring-torus equations over each native B-curve span."""
import sys
from pathlib import Path

prior=Path(sys.argv[1]).read_text()
prior=prior.split('P=json.load(sys.stdin)')[0]
assert 'def examine(p):' in prior
exec(prior)


def polynomial(P,r):
    s=r['signature']
    O=vr(s['p'])
    Q=[sub(x[:3],sc(O,x[3]))for x in P]
    W=[x[3]for x in P]
    squared=product(W,W)
    norm=[sum(c)for c in zip(*(product(a,a)for a in zip(*Q)))]
    if r['type']=='SPHERE':
        R=F(s['r'])
        if R<=0:return None
        return sub(norm,sc(squared,R*R))
    assert r['type']=='TORUS'
    A=vr(s['a']);D=dot(A,A)
    M,m=F(s['M']),F(s['m'])
    if not D or not M>m>0:return None
    L=add(norm,sc(squared,M*M-m*m))
    axial=[dot(x,A)for x in Q]
    radial=sub(sc(norm,D),product(axial,axial))
    return sub(sc(product(L,L),D),sc(product(squared,radial),4*M*M))


evidence={}

def support(P,r):
    a=polynomial(P,r)
    if a is None:
        return 'invalid literal support parameters'
    W=[x[3]for x in P]
    b=product(W,W)
    power=2
    if r['type']=='TORUS':
        A=vr(r['signature']['a'])
        b=sc(product(b,b),dot(A,A))
        power=4
    assert len(a)==len(b) and all(x>0 for x in b)
    E=evidence.setdefault(r.get('fin'),dict(unitsPower=power,upper=F(0),lower=F(0),firstPiece=None,tested=0))
    E['tested']+=1
    E['upper']=max(E['upper'],max(abs(x/y)for x,y in zip(a,b)))
    if not any(a):
        return True
    # A nonzero polynomial of degree at most n has a nonzero
    # witness among these n+1 distinct exact in-span points.
    n=len(a)-1
    for j in range(n+1):
        u=F(j+1,n+2)
        B=[comb(n,i)*u**i*(1-u)**(n-i)for i in range(n+1)]
        v=dot(a,B)
        if v:
            residual=abs(v/dot(b,B))
            if residual>E['lower']:
                E['lower']=residual
                E['firstPiece']=dict(piece=E['tested']-1,spanUnitParameter=str(u))
            return False
    raise AssertionError('nonzero Bernstein coefficients without corresponding interior value')


O=[0,0,0]
sphere={'signature':dict(p=O,r=1),'type':'SPHERE'}
torus={'signature':dict(p=O,a=[0,0,1],M=2,m=1),'type':'TORUS'}
C=[[1,0,0,1],[1,1,0,1],[0,2,0,2]]
T=[[3,0,0,1],[3,0,1,1],[4,0,2,2]]
assert support(list(map(vr,C)),sphere)
assert support(list(map(vr,T)),torus)
C[1][2]=F(1,2**42)
T[1][1]=F(1,2**42)
assert support(list(map(vr,C)),sphere)is False
assert support(list(map(vr,T)),torus)is False
P=json.load(sys.stdin)
assert all(any(f['signature']for f in r['fs'])for r in P)
out=[]
for x in P:
    evidence.clear()
    row=examine(x)
    for witness in row.get('finiteIdentitySupports',[]):
        e=evidence.get(witness['fin'])
        if e:
            witness['implicitResidual']={**e,'upper':str(e['upper']),'lower':str(e['lower'])}
    out.append(row)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
