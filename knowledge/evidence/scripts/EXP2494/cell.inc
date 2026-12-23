if (pc,depth,addr)==(8,12,1208):
    U,V=[(min(x),max(x)) for x in uv]
    k=A[24]
    assert A[23]<=U[0]<k<U[1]<=A[27] and A[24:27]==(k,k,k)
    assert B[47]<=V[0]<V[1]<=B[48]
    def coeff(K,p,i,lo,hi):
        return [bern(p,lambda t:basis(K,p,i,lo+(hi-lo)*t)[r]) for r in range(p+1)]
    traces=[]; ranges=[]
    for i,lo,hi in [(23,U[0],k),(26,k,U[1])]:
        X=coeff(A,pa,i,lo,hi);Y=coeff(B,pb,47,*V)
        H=[[tuple(sum(X[x][r]*Y[y][s]*control(i-pa+x,47-pb+y)[d] for x in range(pa+1) for y in range(pb+1)) for d in range(4)) for s in range(pb+1)] for r in range(pa+1)]
        for t,z in [(Q(1,7),Q(3,11)),(Q(0),Q(1)),(Q(1),Q(0))]:
            assert [cast([cast([a[d] for a in row],z) for row in H],t) for d in range(4)]==h_at(i,47,lo+(hi-lo)*t,V[0]+(V[1]-V[0])*z)
        traces.append(H[-1 if i==23 else 0])
        assert all(g[3]==1 for row in H for g in row)
        E=[dot([g[d]-O[d] for d in range(3)],N) for row in H for g in row]
        assert max(E)<0
        ranges.append(dict(cell=[i,47],allNegative=True,coefficients=len(E),distanceSquaredMetresBand=[power_floor(max(E)**2/norm2),power_floor(min(E)**2/norm2)+1],digest=sha256(repr(E).encode()).hexdigest()))
    assert traces[0]==traces[1]
    print(json.dumps(dict(boxes=ranges,homogeneousKnotEdgesEqual=True,edgeDigest=sha256(repr(traces[0]).encode()).hexdigest()),sort_keys=True),file=sys.stderr)
