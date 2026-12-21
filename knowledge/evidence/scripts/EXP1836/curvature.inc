from itertools import product

def basis_jets(axis,t):
    p,n,K,_,_=axis
    a=[(Q(x<=t<y),Q(0),Q(0)) for x,y in zip(K,K[1:])]
    for k in range(1,p+1):
        points=[]
        for i in range(len(a)-1):
            m=K[i+k]-K[i]
            l=K[i+k+1]-K[i+1]
            u,v=a[i],a[i+1]
            points.append(((u[0]*(t-K[i])/m if m else 0)+(v[0]*(K[i+k+1]-t)/l if l else 0),
                           (k*u[0]/m if m else 0)-(k*v[0]/l if l else 0),
                           (k*u[1]/m if m else 0)-(k*v[1]/l if l else 0)))
        a=points
    assert len(a)==n and tuple(map(sum,zip(*a)))==(1,0,0)
    return a

def combine(C,L,M):
    V=len(M)
    return tuple(sum(a*b*C[j*V+k][i] for j,a in enumerate(L) for k,b in enumerate(M) if a and b)
                 for i in range(4))

def deriv(axes,C,axis):
    p,n,K,_,_=axes[axis]
    assert p>=1
    u,v=(x[1] for x in axes)
    result=[]
    if axis==0:
        it=((i,j,C[i*v+j],C[(i+1)*v+j]) for i in range(u-1) for j in range(v))
    else:
        it=((j,i,C[i*v+j],C[i*v+j+1]) for i in range(u) for j in range(v-1))
    for i,_,a,b in it:
        den=K[i+p+1]-K[i+1]
        q=Q(p)/den if den else Q(0)
        result.append(tuple(q*(y-x) for x,y in zip(a,b)))
    next_axes=list(axes)
    next_axes[axis]=(p-1,n-1,K[1:-1],(K[p],K[n]),(K[p],K[n]))
    return next_axes,result

def step2(axes,C,du,dv):
    for axis,k in enumerate((du,dv)):
        for _ in range(k):
            axes,C=deriv(axes,C,axis)
    return axes,C

def support_sign(P):
    m=P[0,0][3]
    assert m>0
    S=tuple(a/m for a in P[0,0][:3])
    Su,Sv=[tuple((x-v[3]*y)/m for x,y in zip(v[:3],S)) for v in (P[1,0],P[0,1])]
    Suu,Suv,Svv=[tuple((r-w[3]*s-m0-k0)/m for r,s,m0,k0 in zip(w[:3],S,a,b))
                for w,a,b in ((P[2,0],[P[1,0][3]*x for x in Su],[P[1,0][3]*x for x in Su]),
                              (P[1,1],[P[1,0][3]*x for x in Sv],[P[0,1][3]*x for x in Su]),
                              (P[0,2],[P[0,1][3]*x for x in Sv],[P[0,1][3]*x for x in Sv]))]
    N=tuple(Su[(i+1)%3]*Sv[(i+2)%3]-Su[(i+2)%3]*Sv[(i+1)%3] for i in range(3))
    if not any(N):return 'singular'
    e,f,g=[sum(a*b for a,b in zip(N,x)) for x in (Suu,Suv,Svv)]
    d=e*g-f*f
    return 'positive' if d>0 else 'negative' if d<0 else 'zero'
def synthetic(a,b,c,d):
    return {(0,0):(Q(0),Q(0),Q(0),Q(1)),(1,0):(Q(1),Q(0),Q(0),Q(0)),(0,1):(Q(0),Q(1),Q(0),Q(0)),
            (2,0):(Q(0),Q(0),Q(a),Q(0)),(1,1):(Q(0),Q(0),Q(b),Q(0)),
            (0,2):(Q(0),Q(0),Q(c),Q(0))}
assert support_sign(synthetic(0,0,0,0))=='zero'
assert support_sign(synthetic(2,0,2,0))=='positive'
assert support_sign(synthetic(0,1,0,0))=='negative'
prior=json.loads(Path(sys.argv[2]).read_text())
assert checks==prior
report=[]
for ids,grid in curvatureInput.items():
    axes,C=build(grid)
    # Spread the interior controls over first, middle and last occupied cells.
    uv=[]
    for p,n,K,_,_ in axes:
        spans=span_values(K,p,n)
        selected=[spans[k] for k in sorted({0,len(spans)//2,len(spans)-1})]
        uv.append([(i,t,lo+(hi-lo)*Q(t,5)) for i,lo,hi in selected for t in (1,2,3,4)])
    orders=[(0,0),(1,0),(0,1),(2,0),(1,1),(0,2)]
    diff=[step2(axes,C,*v) for v in orders]
    # First check the direct basis jets and derivative-control identities at every selected point.
    found=[]
    for u,v in product(*uv):
        t,z=u[-1],v[-1]
        U,V=basis_jets(axes[0],t),basis_jets(axes[1],z)
        G={}
        for (a,b),(AX,CC) in zip(orders,diff):
            q=combine(C,[x[a] for x in U],[x[b] for x in V])
            iu,w=weights(AX[0],t)
            iv,j=weights(AX[1],z)
            L=[Q(0)]*AX[0][1]; M=[Q(0)]*AX[1][1]
            L[iu:iu+len(w)]=w; M[iv:iv+len(j)]=j
            assert combine(CC,L,M)==q
            G[a,b]=q
        found.append([[u[0],u[1]],[v[0],v[1]],support_sign(G)])
    report.append([*ids,found])
assert len(report)==14
print(json.dumps(report,sort_keys=True,separators=(',',':')))
