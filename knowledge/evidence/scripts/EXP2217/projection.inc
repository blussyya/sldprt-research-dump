from bisect import bisect_right


def Bsplit(C,f):
    left,right=[C[0]],[C[-1]]
    while len(C)>1:
        C=[tuple((1-f)*a+f*b for a,b in zip(p,q)) for p,q in zip(C,C[1:])]
        left.append(C[0]);right.append(C[-1])
    return left,right[::-1]


def restrict(C,a,b):
    assert 0<=a<=b<=1
    if a==b:return [exact_polynomial(C,a)]
    if b<1:C=Bsplit(C,b)[0]
    if a>0:C=Bsplit(C,a/b)[1]
    return C


def product(a,b):
    d=len(a)-1;e=len(b)-1
    return [sum(a[i]*b[k-i]*comb(d,i)*comb(e,k-i) for i in range(max(0,k-e),min(d,k)+1))/comb(d+e,k) for k in range(d+e+1)]


def progress_positive(C,D):
    d=len(C)-1;N=[inner(c[:3],D) for c in C];W=[c[3] for c in C]
    A=[d*(v-u) for u,v in zip(N,N[1:])];B=[d*(v-u) for u,v in zip(W,W[1:])]
    delta=diff(product(A,W),product(N,B))
    return all(x>0 for x in W) and all(v>=0 for v in delta) and any(v>0 for v in delta)


def controls_for(f,F,d):
    Y=[]
    for a,b in zip(F,F[1:]):
        C=bezier([f(a+(b-a)*Q(j,d)) for j in range(d+1)])
        q=Q(1,11);assert exact_polynomial(C,q)==f(a+(b-a)*q)
        if Y:assert tuple(u/Y[-1][-1][3] for u in Y[-1][-1][:3])==tuple(v/C[0][3] for v in C[0][:3])
        Y.append(C)
    return Y


def full_progress_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,V,edge):
    # This witness uses the projected affine plane chart, not an inferred kernel chart.
    D=diff(V[1],V[0]);DD=inner(D,D)
    assert DD>0
    F={Q(0),Q(1)};R={Q(0),Q(1)}
    for t,n in Counter(a[2]).items():
        if bp[0]<t<bp[1]:
            assert n<=a[0];F.add((t-bp[0])/(bp[1]-bp[0]))
    assert b[0]==1
    T=sorted({*bs,*[x for x in b[2] if bs[0]<x<bs[1]]})
    for t in T:R.add((bs[1]-t)/(bs[1]-bs[0]))
    for p,q in zip(T,T[1:]):
        L=us(p);H=us(q)
        for i,axis in enumerate(G[0]):
            d,n,K,_,_=axis;lo,hi=sorted((L[i],H[i]))
            for t,m in Counter(K).items():
                if lo<t<hi:
                    assert m<=d
                    u=p+(q-p)*(t-L[i])/(H[i]-L[i]);assert us(u)[i]==t
                    R.add((bs[1]-u)/(bs[1]-bs[0]))
                elif lo!=hi and K[d]<t<K[n] and t in (lo,hi): assert m<=d
    def plane(t):
        u,v=up(bp[0]+t*(bp[1]-bp[0]));return (*(o+u*x+v*y for o,x,y in zip(O,J,Y)),Q(1))
    def peer(t):
        u,v=us(bs[1]-t*(bs[1]-bs[0]));return hym(G,u,v)
    C=controls_for(plane,sorted(F),a[0]);B=controls_for(peer,sorted(R),sum(r[0] for r in G[0]))
    pre={'planePieces':len(C),'peerPieces':len(B),'planeMonotonePieces':sum(progress_positive(c,D) for c in C),
         'peerMonotonePieces':sum(progress_positive(c,D) for c in B)}
    if any(not progress_positive(c,D) for c in [*C,*B]):return pre|{'refused':'unproved projection monotonicity'}
    def proj(H):return inner(H[:3],D)/H[3]
    def basis(Y):
        levels=[proj(Y[0][0])]+[proj(c[-1]) for c in Y]
        assert all(p<q for p,q in zip(levels,levels[1:]))
        return levels
    L0,L1=basis(C),basis(B)
    def Qlevel(v,q):return v[0]+q*(v[-1]-v[0])
    def make_inverse(Y,levels):
        def power(C):
            d=len(C)-1
            return [sum(C[i]*comb(d,i)*comb(d-i,k-i)*(-1)**(k-i) for i in range(k+1)) for k in range(d+1)]
        def horner(A,t):
            out=Q(0)
            for z in reversed(A):out=out*t+z
            return out
        coefficients=[(power([inner(c[:3],D) for c in P]),power([c[3] for c in P])) for P in Y]
        def level(i,t):
            a,b=coefficients[i];w=horner(b,t);assert w>0
            return horner(a,t)/w
        for i,P in enumerate(Y):
            for t in (Q(0),Q(1,11),Q(1)):assert level(i,t)==proj(exact_polynomial(P,t))
        @cache
        def inverse(q):
            if q==0:return 0,Q(0),Q(0)
            if q==1:return len(Y)-1,Q(1),Q(1)
            v=Qlevel(levels,q);i=bisect_right(levels,v)-1
            assert 0<=i<len(Y)
            if levels[i]==v:return i,Q(0),Q(0)
            a,b=Q(0),Q(1)
            for _ in range(27):
                m=(a+b)/2;u=level(i,m)
                if u==v:return i,m,m
                if u>v:b=m
                else:a=m
            assert level(i,a)<=v<=level(i,b)
            return i,a,b
        def perp(p):
            h=proj(p)/DD
            return tuple(v/p[3]-h*x for v,x in zip(p[:3],D))
        @cache
        def perp_range(l,r):
            i,a,_=inverse(l);j,_,b=inverse(r)
            assert i<=j
            T=[]
            for k in range(i,j+1):
                for h in restrict(Y[k],a if k==i else Q(0),b if k==j else Q(1)):
                    assert h[3]>0
                    T.append(perp(h))
            return tuple((min(p),max(p)) for p in zip(*T))
        return perp_range
    M0,M1=make_inverse(C,L0),make_inverse(B,L1)
    def d_interval(l,r):
        q0,q1=M0(l,r),M1(l,r)
        U=sorted((Qlevel(L0,l)-Qlevel(L1,l),Qlevel(L0,r)-Qlevel(L1,r)))
        signs=[tuple((a-d,b-c)) for (a,b),(c,d) in zip(q0,q1)]
        square=lambda a,b:(Q(0) if a<=0<=b else min(a*a,b*b),max(a*a,b*b))
        h0,h1=square(*U)
        ranges=[square(*xs) for xs in signs]
        return h0/DD+sum(a for a,b in ranges),h1/DD+sum(b for a,b in ranges)
    stack=[(Q(0),Q(1),0)];valid=0;maxDepth=0;uncertain=0;upper=Q(0);seen=0
    while stack:
        l,r,k=stack.pop();seen+=1
        lo,hi=d_interval(l,r)
        if hi<edge*edge:
            valid+=1;upper=max(hi,upper);maxDepth=max(k,maxDepth);continue
        m=(l+r)/2
        x,y=d_interval(m,m)
        if x>edge*edge:
            return pre|{'excludedProgressPairing':True,'fraction':str(m),'lowerDistancePicometres':isqrt(x.numerator*10**24//x.denominator),
                        'intervalChecks':seen}
        if k==12 or seen>=12000:uncertain+=1
        else:stack.extend(((m,r,k+1),(l,m,k+1)))
    h=isqrt(upper.numerator*10**24//upper.denominator)+1
    return pre|{'allBelowEdgeWord':uncertain==0,'provedProgressIntervals':valid,'unresolvedProgressIntervals':uncertain,
                 'maxDepth':maxDepth,'upperDistancePicometreCeiling':h if uncertain==0 else None,'intervalChecks':seen}
