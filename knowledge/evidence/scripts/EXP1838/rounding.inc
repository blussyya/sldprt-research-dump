
from math import nextafter,inf,isfinite

def round_cell(x):
    v=float(x)
    assert isfinite(v) and Q(v)==x
    A,B=nextafter(v,-inf),nextafter(v,inf)
    assert isfinite(A) and isfinite(B)
    return (Q(A)+x)/2,(x+Q(B))/2

def add(A,B):
    return A[0]+B[0],A[1]+B[1]

def sub(A,B):
    return A[0]-B[1],A[1]-B[0]

def mul(A,B):
    u=[a*b for a,b in product(A,B)]
    return min(u),max(u)

def sq_box(A):
    a,b=A
    return (min(a*a,b*b) if a*b>0 else Q(0)),max(a*a,b*b)

def div(A,B):
    assert B[0]>0
    return mul(A,(1/B[1],1/B[0]))

def sum_box(v):
    z=list(v)
    return sum(a for a,b in z),sum(b for a,b in z)

def dot_box(A,B):
    return sum_box(mul(a,b) for a,b in zip(A,B))

def contract_box(C,L,M):
    n=len(M)
    return tuple(sum_box(mul(C[i*n+j][k],(a*b,a*b)) for i,a in enumerate(L)
                         for j,b in enumerate(M) if a and b) for k in range(4))

def grid_box(C,rational):
    r=[tuple(round_cell(x) if i<3 or rational else (Q(1),Q(1)) for i,x in enumerate(row)) for row in C]
    assert all(w[3][0]>0 for w in r)
    return r

def curvature_box(J):
    W=J[0,0][3]
    assert W[0]>0
    S=tuple(div(x,W) for x in J[0,0][:3])
    def derivative(k):
        T=J[k]
        return tuple(div(sub(x,mul(T[3],y)),W) for x,y in zip(T[:3],S))
    Su,Sv=derivative((1,0)),derivative((0,1))
    def derivative2(k,v1,v2):
        T=J[k]
        return tuple(div(sub(sub(sub(x,mul(T[3],s)),mul(v1[0],a)),mul(v2[0],b)),W)
                     for x,s,a,b in zip(T[:3],S,v1[1],v2[1]))
    U,V=J[1,0][3],J[0,1][3]
    UU,UV,VV=(derivative2(k,a,b) for k,a,b in (
        ((2,0),(U,Su),(U,Su)),((1,1),(U,Sv),(V,Su)),((0,2),(V,Sv),(V,Sv))))
    N=tuple(sub(mul(Su[(i+1)%3],Sv[(i+2)%3]),mul(Su[(i+2)%3],Sv[(i+1)%3])) for i in range(3))
    norm2=sum_box(map(sq_box,N))
    e,f,g=[dot_box(N,x) for x in (UU,UV,VV)]
    D=sub(mul(e,g),sq_box(f))
    return W,norm2,D

def exponents(X):
    def e(x):
        if x<=0:return None
        a=x.numerator.bit_length()-x.denominator.bit_length()
        a-=x<Q(2)**a
        assert Q(2)**a<=x<Q(2)**(a+1)
        return a
    return e(X[0]),None if X[1]<=0 else e(X[1])+1

result=[]
for *ids,points in report:
    positives=[x for x in points if x[-1]=='positive']
    if not positives:continue
    grid=curvatureInput[tuple(ids)]
    axes,C=build(grid)
    boxes=grid_box(C,grid['rat'])
    rows=[]
    for ul,vl,state in positives:
        T=[axes[i][2][k]+(axes[i][2][k+1]-axes[i][2][k])*Q(j,5)
           for i,(k,j) in enumerate([ul,vl])]
        U,V=[basis_jets(a,t) for a,t in zip(axes,T)]
        J={}
        for m,n in orders:
            L=[x[m] for x in U];M=[y[n] for y in V]
            K=contract_box(boxes,L,M)
            assert all(a<=b<=c for (a,c),b in zip(K,combine(C,L,M)))
            J[m,n]=K
        m,n,d=curvature_box(J)
        k=div(d,sq_box(n)) if min(n[0],d[0])>0 else None
        rows.append([ul,vl,exponents(m),exponents(n),exponents(d),exponents(k) if k else None])
    result.append([*ids,grid['rat'],rows])
assert len(result)==4
print(json.dumps(result,sort_keys=True,separators=(',',':')))
