import numpy as np
from scipy.optimize import minimize_scalar

def evalFloat(P):
    rows=[(float(a),float(b),np.array(C,dtype=float),k) for a,b,C,k in P]
    def proc(t):
        for a,b,C,k in rows:
            if a<=t<=b:
                if k is not None and slots(hi-Q(t)*(hi-lo))[1]!=k:continue
                u=(t-a)/(b-a);n=len(C)-1
                h=np.array([comb(n,i)*u**i*(1-u)**(n-i) for i in range(n+1)])@C
                return h[:3]/h[3]
        raise ValueError(t)
    return proc
f,g=evalFloat(PP),evalFloat(BP)
grid=np.linspace(0,1,1201); Gp=np.array([g(float(t)) for t in grid])
def d2float(a,b):v=a-b;return v@v
knots=[(Q(0),Q(0))]
n=1024
approx=[]
for k in range(1,n):
    t=k/n;P=f(t)
    j=int(np.argmin(np.sum((Gp-P)**2,axis=1)))
    a,b=float(grid[max(0,j-2)]),float(grid[min(len(grid)-1,j+2)])
    z=minimize_scalar(lambda u:d2float(g(u),P),bounds=(a,b),method='bounded',options={'xatol':1e-14}).x
    z=max(knots[-1][1],Q(round(z*2**40),2**40))
    knots.append((Q(k,n),z));approx.append(d2float(g(float(z)),P))
knots.append((Q(1),Q(1)))
assert all(a<c and b<=d for (a,b),(c,d) in zip(knots,knots[1:]))
assert knots[0]==(0,0) and knots[-1]==(1,1)
def magnitude(C,B,s):
    assert all(w[3]>0 for w in B)
    W=[q[3] for q in B]
    R=[[x-y for x,y in zip(product([q[k] for q in C],W),product([Q(1)]*len(C),[q[k] for q in B]))] for k in range(3)]
    D=[sum(v)-s*s*q for v,q in zip(zip(*(product(x,x) for x in R)),product(product([Q(1)]*len(C),W),product([Q(1)]*len(C),W)))]
    stack=[(tuple((v,) for v in D),0)]
    while stack:
        X,k=stack.pop()
        if all(b[0]<0 for b in X):continue
        if k>=8 or exact_polynomial(X,Q(1,2))[0]>=0:return False
        A,B=split(X);stack.extend(((A,k+1),(B,k+1)))
    return True
cutsP=sorted({q for a,b,C,k in PP for q in (a,b)})
cutsB=sorted({q for a,b,C,k in BP for q in (a,b)})
def candidates(P,a,b):
    out=[]
    for u,v,C,k in P:
        if u<=a<=b<=v:out.append(restrict(C,(a-u)/(v-u),(b-u)/(v-u)))
    assert out
    return out
assert D0>shift
unproved=0; pieces=0; actualViolations=[]; withheldWithoutWitness=0
for (p0,q0),(p1,q1) in zip(knots,knots[1:]):
    breaks={Q(0),Q(1)}
    for K,a,b in ((cutsP,p0,p1),(cutsB,q0,q1)):
        if a!=b:breaks.update((u-a)/(b-a) for u in K if a<u<b)
    for l,r in zip(sorted(breaks),sorted(breaks)[1:]):
        A=candidates(PP,p0+l*(p1-p0),p0+r*(p1-p0))
        B=candidates(BP,q0+l*(q1-q0),q0+r*(q1-q0))
        pieces+=1
        if not all(magnitude(x,y,D0-shift) for x in A for y in B):
            unproved+=1; found=False
            for t in (l,(l+r)/2,r):
                p=p0+t*(p1-p0);q=q0+t*(q1-q0)
                X0=actual_plane(p);Y0=on_actual_peer(q)
                X1=tuple(a/X0[3] for a in X0[:3]);Y1=tuple(a/Y0[3] for a in Y0[:3])
                d=d2(X1,Y1)
                if d>(D0+shift)**2:
                    low=Q(isqrt(d.numerator*10**24//d.denominator))-shift*10**12
                    actualViolations.append([str(p),str(q),low.numerator//low.denominator]);found=True
                    break
            withheldWithoutWitness+=not found
out.update(rationalMapKnots=len(knots),certifiedBothCharts=(unproved==0),
    checkPieces=pieces,unprovedPieces=unproved,strictActualPairViolations=actualViolations,withheldWithoutActualViolationWitness=withheldWithoutWitness,
    knotsDigest=sha256(json.dumps([[str(a),str(b)] for a,b in knots]).encode()).hexdigest())
out.pop('allIntervalsBelowEdgeWord');out.pop('checkedIntervals')
