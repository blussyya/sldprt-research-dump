
def product(a,b):
    da,db=len(a)-1,len(b)-1
    return [sum(a[i]*b[k-i]*Q(comb(da,i)*comb(db,k-i),comb(da+db,k))
                for i in range(max(0,k-db),min(da,k)+1)) for k in range(da+db+1)]


def sturm_count(C, cutoff):
    d=len(C)-1
    power=[sum(C[i]*comb(d,i)*comb(d-i,k-i)*(-1)**(k-i)
               for i in range(k+1)) for k in range(d+1)]
    power[0]-=cutoff
    def trim(a):
        while a and not a[-1]:a.pop()
        return a
    def remainder(a,b):
        a=a.copy()
        while len(a)>=len(b):
            j=len(a)-len(b);q=a[-1]/b[-1]
            for i,v in enumerate(b,j):a[i]-=q*v
            trim(a)
        return [-v for v in a]
    p=trim(power)
    assert p and p[0]>0 and sum(p)>0
    if len(p)==1:return 0
    chain=[p,[i*c for i,c in enumerate(p) if i]]
    while z:=remainder(*chain[-2:]):chain.append(z)
    def variation(f):
        signs=[cmp(v) for q in chain if (v:=f(q))]
        return sum(a!=b for a,b in zip(signs,signs[1:]))
    return variation(lambda x:x[0])-variation(sum)


def directed_checks(a,b,G,bp,bs,up,us,O,N,X,Y,J,p0,compare,edge):
    assert X==J and inner(N,N)>0 and not any(p0['flags'])
    R=F(p0['C']);mx=[max(map(abs,R[i::2])) for i in range(2)]
    shift=Q(0)
    for u,P in zip(mx,(X,Y)):
        l,h=sqrt_iv(inner(P,P));shift+=u*max(abs(l-1),abs(h-1))
    threshold=(edge+shift)**2
    breaks=sorted({*bp,*[x for x in a[2] if bp[0]<x<bp[1]]})
    d=a[0]
    assert all(a[2].count(t)<=d for t in breaks[1:-1])
    def plane(t):
        u,v=up(t)
        return tuple(o+u*x+v*y for o,x,y in zip(O,X,Y))
    coeff=[]
    for l,h in zip(breaks,breaks[1:]):
        C=bezier([plane(l+(h-l)*Q(i,d)) for i in range(d+1)])
        q=Q(1,11);assert exact_polynomial(C,q)==plane(l+(h-l)*q)
        coeff.append((l,h,C))
    rows=[]
    for r in compare:
        f=Q(r['fraction'])
        if not r['supportAdmitted'] or r.get('normalizedVsEdge')!=1:continue
        q=bs[1]-f*(bs[1]-bs[0]);u,v=us(q);P=eval_grid(G,u,v)
        assert P==direct(G,u,v) and P is not None
        dist=inner(diff(P,O),N)**2/inner(N,N)
        if dist>edge**2:
            rows.append(dict(fraction=str(f),kind='supportPlane',distanceLowerPicometres=isqrt(dist.numerator*10**24//dist.denominator)))
            continue
        pending=[]; squares=[]
        for a0,b0,C in coeff:
            V=[[r[k]-P[k] for r in C] for k in range(3)]
            U=[product(z,z) for z in V]
            W=tuple(sum(w) for w in zip(*U));squares.append(W)
            pending.append((a0,b0,[(w,) for w in W],0))
        unresolved=0;W=[];closer=False
        while pending:
            l,h,C,k=pending.pop();L=min(q[0] for q in C)
            if L>threshold:W.append(L);continue
            m=(l+h)/2;T=exact_polynomial(C,Q(1,2))[0]
            if T<=threshold:
                assert T==d2(plane(m),P)
                closer=True;break
            if k==12:unresolved+=1;continue
            L,R=split(C); pending.extend(((m,h,R,k+1),(l,m,L,k+1)))
        if not closer and not unresolved:
            W0=min(W); D=isqrt(W0.numerator*10**24//W0.denominator)
            psi=Q(D)-shift*10**12; D=psi.numerator//psi.denominator
            roots=sum(sturm_count(C,(Q(D,10**12)+shift)**2) for C in squares)
            assert roots==0 and Q(D,10**12)>edge
            rows.append(dict(fraction=str(f),kind='directedFiniteTrim',distanceLowerPicometres=D,independentSturmRootCount=roots))
        else:rows.append(dict(fraction=str(f),kind='notProved',unresolvedPieces=unresolved,affineValueAtOrBelowConservativeBar=closer))
    return rows
