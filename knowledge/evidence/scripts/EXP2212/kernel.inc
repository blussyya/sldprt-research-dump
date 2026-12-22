def projection(P):return inner(P[:3],D)/P[3]

def power(A):
    d=len(A)-1
    return tuple(sum(A[i]*comb(d,i)*comb(d-i,j-i)*(-1)**(j-i) for i in range(j+1)) for j in range(d+1))

def hpoly(A,t):
    x=Q(0)
    for v in reversed(A):x=x*t+v
    return x


def on_actual_peer(t):
    u=hi-t*(hi-lo)
    return hym(G,*uv(u))


def project_factory(P,peerflag):
    Z=[(p,q,branch,power([inner(h[:3],D) for h in C]),power([h[3] for h in C])) for p,q,C,branch in P]
    def proj(t):
        for a,b,k,A,B in Z:
            if not a<=t<=b:continue
            if k is not None and slots(hi-t*(hi-lo))[1]!=k:continue
            u=(t-a)/(b-a);w=hpoly(B,u);assert w>0
            return hpoly(A,u)/w
        raise AssertionError('uncovered parameter')
    for a,b,C,k in P:
        for f in (Q(0),Q(1,11),Q(3,11),Q(1)):
            t=a+(b-a)*f
            if k is not None and slots(hi-t*(hi-lo))[1]!=k:continue
            actual=on_actual_peer(t) if peerflag else actual_plane(t)
            assert projection(exact_polynomial(C,f))==proj(t)==projection(actual)
    return proj


def factory(P,peerflag):
    query=project_factory(P,peerflag);y0,y1=query(Q(0)),query(Q(1));assert y0<y1
    @cache
    def inverse(q):
        if q==0:return Q(0),Q(0)
        if q==1:return Q(1),Q(1)
        v=y0+q*(y1-y0);a,b=Q(0),Q(1)
        for _ in range(25):
            m=(a+b)/2;z=query(m)
            if z==v:return m,m
            if z<v:a=m
            else:b=m
        assert query(a)<=v<=query(b)
        return a,b
    def perp(c):
        p=projection(c)/DD
        return tuple(u/c[3]-p*x for u,x in zip(c[:3],D))
    @cache
    def bounds(a,b):
        l=inverse(a)[0];h=inverse(b)[1];states=[]
        for u,v,C,_ in P:
            p,q=max(l,u),min(h,v)
            if p>q:continue
            R=restrict(C,(p-u)/(v-u),(q-u)/(v-u))
            assert all(z[3]>0 for z in R)
            states.extend(perp(z) for z in R)
        assert states
        return tuple((min(q),max(q)) for q in zip(*states))
    return (y0,y1),bounds,inverse

F0,A,i0=factory(PP,False);F1,B,i1=factory(BP,True)

def linear(y,t):return y[0]+t*(y[1]-y[0])
def squares(l,h):return ((min(l*l,h*h) if l*h>0 else Q(0)),max(l*l,h*h))

def distance(a,b):
    S=sorted([linear(F0,a)-linear(F1,a),linear(F0,b)-linear(F1,b)])
    R=squares(*S)
    out=[R[0]/DD,R[1]/DD]
    for x,y in zip(A(a,b),B(a,b)):
        p,q=squares(x[0]-y[1],x[1]-y[0]);out[0]+=p;out[1]+=q
    return out

stack=[(Q(0),Q(1),0)];upper=Q(0);ok=0;seen=0;unproved=0;maxDepth=0;bad=None
while stack:
    a,b,k=stack.pop();seen+=1
    l,h=distance(a,b)
    if h<D0*D0:
        ok+=1;upper=max(upper,h);maxDepth=max(maxDepth,k);continue
    m=(a+b)/2;lo2,hi2=distance(m,m)
    if lo2>D0*D0:
        bad=dict(fraction=str(m),lowerDistancePicometres=isqrt(lo2.numerator*10**24//lo2.denominator));break
    if k>=13:unproved+=1
    else:stack.extend(((m,b,k+1),(a,m,k+1)))

out=dict(edge=row['edge'],source=row['hash'],frame=row['frame'],planePieces=len(PP),copiedPeerAlternatives=len(BP),
         hasIrrationalPeerKnot=True,monotonePlaneProgress=True,monotonePeerProgress=True,progressIntervals=ok,
         maxDepth=maxDepth,checkedIntervals=seen,unprovedIntervals=unproved,unprocessedIntervals=len(stack)+int(bad is not None),failedPointAt=bad)
out['allIntervalsBelowEdgeWord']=not unproved and bad is None
if out['allIntervalsBelowEdgeWord']:out['upperDistancePicometreCeiling']=isqrt(upper.numerator*10**24//upper.denominator)+1
