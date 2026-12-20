"""Compare held chart endpoints to literal offset and cylindrical supports."""
import json
import sys
from functools import lru_cache
from fractions import Fraction as F
from math import isqrt


def q(a): return tuple(map(F,a))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def scale(a,j): return tuple(x*j for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def sqrt_bounds(x, S=10**38):
    assert x>=0
    T=x.numerator*S*S
    a=isqrt(T//x.denominator)
    return F(a,S),F(a+int(a*a*x.denominator!=T),S)


def basis(K,p,n,x):
    assert K[p]<=x<=K[n]
    k0=tuple(i for i,(a,b)in enumerate(zip(K,K[1:])) if a<b and a<=x<=b and p<=i<n)

    def one(i0):
        @lru_cache(maxsize=None)
        def b(i,m,r):
            if m==0:
                return F(i==i0) if r==0 else F(0)
            w1,w2=K[i+m]-K[i],K[i+m+1]-K[i+1]
            if r:
                return (F(m)/w1*b(i,m-1,r-1) if w1 else 0)-(F(m)/w2*b(i+1,m-1,r-1) if w2 else 0)
            return ((x-K[i])/w1*b(i,m-1,r) if w1 else 0)+((K[i+m+1]-x)/w2*b(i+1,m-1,r) if w2 else 0)
        V=tuple(tuple(b(i,p,r)for i in range(n))for r in (0,1))
        assert sum(V[0])==1 and sum(V[1])==0
        return i0,V

    assert k0
    return list(map(one,k0))


def data(op):
    u,v=op['n']
    assert len(op['controls'])==u*v*4
    c=q(op['controls'])
    T=[[c[(i*v+j)*4:(i*v+j+1)*4] for j in range(v)]for i in range(u)]
    assert all(t[3]>0 for r in T for t in r)
    ks=[[F(x)for x,n in zip(a,b)for _ in range(n)]for a,b in zip(op['knots'],op['mult'])]
    assert all(len(k)==n+d+1 for k,n,d in zip(ks,op['n'],op['degree']))
    return T, ks


def surface(C,U,V):
    def h(i,j):
        return tuple(sum(C[u][v][k]*U[i][u]*V[j][v]for u in range(len(C))for v in range(len(C[u])))for k in range(4))
    H,A,B=h(0,0),h(1,0),h(0,1)
    W=H[3];assert W>0
    P=scale(H[:3],1/W)
    u=scale(sub(A[:3],scale(P,A[3])),1/W)
    v=scale(sub(B[:3],scale(P,B[3])),1/W)
    return P,cross(u,v)


def equality(a,b,n2):
    if a==0 or b==0:
        return a==b==0
    return a*b<0 and a*a*n2==b*b


def ordinate_interval(a,b,n2):
    lo,hi=sqrt_bounds(n2)
    if lo<=0:return None
    w1,w2=a+b/lo,a+b/hi
    return min(w1,w2),max(w1,w2)


def signed_cylinder(P,N,d,base,axis,R):
    axis2=dot(axis,axis)
    assert axis2>0 and R>0
    def transverse(v):return sub(v,scale(axis,dot(axis,v)/axis2))
    W,V=transverse(sub(P,base)),transverse(N)
    n2=dot(N,N);assert n2>0
    X=dot(W,W)+d*d*dot(V,V)/n2
    Y=2*d*dot(V,W)
    square=ordinate_interval(X,Y,n2)
    if square is not None:
        lo,hi=square
        radii=(sqrt_bounds(max(F(0),lo))[0]-R,sqrt_bounds(max(F(0),hi))[1]-R)
        return equality(X-R*R,Y,n2),list(map(str,radii))
    return equality(X-R*R,Y,n2),None


def check(r):
    x,y=q(r['params'])
    controls=[q(r['uv'][i:i+2])for i in range(0,len(r['uv']),2)]
    r0,r1=map(F,(r['knots'][0],r['knots'][-1]))
    assert sorted((x,y))==[r0,r1]
    uv=[controls[0],controls[-1]] if x<y else [controls[-1],controls[0]]
    op=r['operator'];C,K=data(op)
    d=F(op['offset'])*(1 if op['sense']=='+' else -1)
    rs=[]
    for j0,E in enumerate(uv):
        if any(not F(k[0])<=x<=F(k[-1])for k,x in zip(K,E)):
            rs.append({'status':'outside counted base domain'});continue
        if r['cylinder'] is None:
            rs.append({'status':'peer is not CYLINDER'});continue
        co=r['cylinder'];Q,Z,X,R=q(co['base']),q(co['axis']),q(co['x']),F(co['radius'])
        assert dot(Z,Z)==dot(X,X)==1 and dot(X,Z)==0
        rows=[]
        for i,U in basis(K[0],op['degree'][0],op['n'][0],E[0]):
            for j,V in basis(K[1],op['degree'][1],op['n'][1],E[1]):
                P,N=surface(C,U,V)
                if not any(N):
                    rows.append({'cell':[i,j],'status':'normal zero'});continue
                own,dr=signed_cylinder(P,N,d,Q,Z,R)
                flipped,df=signed_cylinder(P,N,-d,Q,Z,R)
                base=r['numeric'][j0];yv=F(base['radial']);lo,hi=map(F,dr)
                cN=q(base['N'])
                assert dot(cN,N)>0 and base['nativeOffset']==op['offset'] and base['nativeSense']==(1 if op['sense']=='+' else -1)
                assert lo-F(1,10**14)<=yv<=hi+F(1,10**14)
                rows.append(dict(cell=[i,j],normalSquared=str(dot(N,N)),numericalMetres=str(yv),status='tested',coincident=own,reversedCoincident=flipped,
                                 signedRadialBoundsMetres=dr,reversedRadialBoundsMetres=df,
                                 numericalAbsoluteDifferenceUpperMetres=str(max(abs(lo-yv),abs(hi-yv)))))
        rs.append({'status':'checked','rows':rows})
    return dict(face=r['face'],edge=r['edge'],h=r['h'],ends=rs,storedEdgeToleranceMetres=r['edgeTol'])


assert equality(F(2),F(-6),F(9))
assert not equality(F(2),F(6),F(9))
assert signed_cylinder(q([1,0,0]),q([1,0,0]),F(1),q([0,0,0]),q([0,0,1]),F(2))[0]
assert not signed_cylinder(q([1,0,0]),q([1,0,0]),-F(1),q([0,0,0]),q([0,0,1]),F(2))[0]
if __name__=='__main__':
    print(json.dumps([check(r)for r in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
