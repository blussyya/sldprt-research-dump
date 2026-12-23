def peer_quadratics(other,O,N,X):
    P=1000000007
    assert all(P%d for d in range(2,31623))
    Y=(N[1]*X[2]-N[2]*X[1],N[2]*X[0]-N[0]*X[2],N[0]*X[1]-N[1]*X[0])
    assert dot(X,N)==0 and dot(X,X)>0 and dot(Y,Y)>0
    assert (other['hostType']=='PLANE' and other['actualHostIdentity'] and
            other['degree']==2 and not other['periodic'] and not other['rational'])
    uv=other['checkInput'];n=other['controls'];m=uv['multiplicity']
    K=tuple(word(k) for k,r in zip(uv['knots'],m,strict=True) for _ in range(r))
    a,b=sorted(word(x['word']) for x in other['parameters'])
    assert len(K)==n+3 and K[2]<=a<b<=K[n]
    U=list(map(word,uv['controls']));assert len(U)==2*n
    C=[tuple(o+X0*u+Y0*v for o,X0,Y0 in zip(O,X,Y)) for u,v in zip(U[::2],U[1::2])]
    out=[]
    for i in range(2,n):
        lo,hi=max(a,K[i]),min(b,K[i+1])
        if lo>=hi:continue
        def sample(t,j):
            return sum(v*C[k][j] for k,v in enumerate(basis(K,2,i,lo+(hi-lo)*t),i-2))
        L,M,Q2=zip(*(power(bern(2,lambda u:sample(u,j))) for j in range(3)))
        assert dot(tuple(x-y for x,y in zip(L,O)),N)==dot(M,N)==dot(Q2,N)==0
        coords=[(k,l,M[k]*Q2[l]-M[l]*Q2[k]) for k,l in ((0,1),(0,2),(1,2))]
        k,l,D=next((k,l,D)for k,l,D in coords if D)
        out.append((i,L,M,Q2,k,l,D))
    assert out
    return out

def coprime_reduction(A,B):
    p=1000000007
    def trim(a):
        while len(a)>1 and not a[-1]:a.pop()
        return a
    def reduce(a):
        a=trim(a[:])
        assert all(isinstance(x,Q) or isinstance(x,int) for x in a)
        a=list(map(Q,a))
        assert all(x.denominator%p for x in a)
        z=[(x.numerator*pow(x.denominator,-1,p))%p for x in a]
        assert a[-1] and z[-1]
        return z
    A,B=reduce(A),reduce(B);degrees=[len(A)-1,len(B)-1]
    while B != [0]:
        lead=pow(B[-1],-1,p)
        while len(A)>=len(B) and A!=[0]:
            k=len(A)-len(B);c=A[-1]*lead
            for i,x in enumerate(B):A[i+k]=(A[i+k]-c*x)%p
            trim(A)
        A,B=B,A
    assert len(A)==1 and A[0]
    return degrees

gcd_rows=[]
