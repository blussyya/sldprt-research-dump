from functools import cache
from math import comb


@cache
def interpolation_inverse(d):
    points=[Q(j,d) for j in range(d+1)]
    a=[[comb(d,i)*t**i*(1-t)**(d-i) for i in range(d+1)]+[Q(j==k) for k in range(d+1)] for j,t in enumerate(points)]
    for i in range(d+1):
        j=next(j for j in range(i,d+1) if a[j][i]);a[i],a[j]=a[j],a[i]
        w=a[i][i];a[i]=[v/w for v in a[i]]
        for j in range(d+1):
            if j!=i:
                w=a[j][i];a[j]=[v-w*u for v,u in zip(a[j],a[i])]
    return [r[d+1:] for r in a]


def bezier(vals):
    I=interpolation_inverse(len(vals)-1)
    return [tuple(sum(w*row[k] for w,row in zip(r,vals)) for k in range(len(vals[0]))) for r in I]


def exact_polynomial(C,t):
    d=len(C)-1
    return tuple(sum(comb(d,i)*t**i*(1-t)**(d-i)*v[k] for i,v in enumerate(C)) for k in range(len(C[0])))


def split(C):
    # Midpoint de Casteljau splits the stored polynomial without a fit.
    left,right=[C[0]],[C[-1]]
    while len(C)>1:
        C=[tuple((a+b)/2 for a,b in zip(i,j)) for i,j in zip(C,C[1:])]
        left.append(C[0]);right.append(C[-1])
    return left,right[::-1]


def hym(S,u,v):
    axes,C=S;(i,U),(j,V)=[boor(ai,x) for ai,x in zip(axes,(u,v))]
    G=(boor(axes[0],u),boor(axes[1],v))
    assert G==(cox(axes[0],u),cox(axes[1],v))
    n=axes[1][1]
    H=tuple(sum(a*b*C[(i+p)*n+j+q][k] for p,a in enumerate(U) for q,b in enumerate(V)) for k in range(4))
    assert H[3]>0 and direct(S,u,v)==tuple(t/H[3] for t in H[:3])
    return H


def interval_add(a,b):return a[0]+b[0],a[1]+b[1]


def interval_mul(a,b):
    z=[p*q for p in a for q in b]
    return min(z),max(z)


def strip_bound(C,O,X,Y,J,mode):
    w=min(z[0] for z in C)
    if w<=0:return None
    largest=[]
    for k,(x,y,j) in enumerate(zip(X,Y,J)):
        if mode=='normalizedGeometric':
            xi=sqrt_iv(inner(J,J));yi=sqrt_iv(inner(Y,Y))
            xi=sorted((j/xi[0],j/xi[1]));yi=sorted((y/yi[0],y/yi[1]));
        else:
            p=x if mode=='rawAffine' else j
            xi,yi=(p,p),(y,y)
        iv=[interval_add((z[3+k],z[3+k]),interval_add(interval_mul((z[1],z[1]),xi),interval_mul((z[2],z[2]),yi))) for z in C]
        largest.append(max(abs(v) for x in iv for v in x))
    return sum(x*x for x in largest)/(w*w)


def whole_affine_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,tEdge):
    ends={Q(0),Q(1)}
    def splitparam(axis,p):
        d,n,ks,_,_=axis
        roots=[t for t in set(ks) if p[0]<t<p[1]]
        assert all(ks.count(t)<=d for t in roots)
        return roots
    for t in splitparam(a,bp):ends.add((t-bp[0])/(bp[1]-bp[0]))
    T=sorted({*bs,*splitparam(b,bs)})
    for t in T:ends.add((bs[1]-t)/(bs[1]-bs[0]))
    for f,g in zip(T,T[1:]):
        L,R=us(f),us(g)
        for i,axis in enumerate(G[0]):
            d,n,ks,_,_=axis
            l,r=sorted((L[i],R[i]))
            for u in set(ks):
                if l<u<r:
                    assert ks.count(u)<=d
                    q=f+(g-f)*(u-L[i])/(R[i]-L[i])
                    assert us(q)[i]==u
                    ends.add((bs[1]-q)/(bs[1]-bs[0]))
                elif l!=r and ks[d]<u<ks[n] and u in (l,r):assert ks.count(u)<=d
    F=sorted(ends);d=a[0]+sum(x[0] for x in G[0]);n=len(F)-1
    assert n>0 and d<=20
    def pack(f):
        u,v=up(bp[0]+f*(bp[1]-bp[0]));U,V=us(bs[1]-f*(bs[1]-bs[0]))
        x,y,z,w=hym(G,U,V)
        return w,u*w,v*w,*(p*w-q for p,q in zip(O,(x,y,z)))
    modes=('rawAffine','orthogonalAffine','normalizedGeometric')
    summaries={m:{'pieces':0,'maxDepth':0,'upper':Q(0),'tooWide':0} for m in modes}
    eye=Q(1,11)
    for f,g in zip(F,F[1:]):
        C=bezier([pack(f+(g-f)*Q(i,d)) for i in range(d+1)])
        assert exact_polynomial(C,eye)==pack(f+(g-f)*eye)
        for mode in modes:
            st=[(C,0)];o=summaries[mode]
            while st:
                P,k=st.pop(); rr=strip_bound(P,O,X,Y,J,mode)
                if rr is not None and rr<tEdge**2:
                    o['pieces']+=1;o['maxDepth']=max(o['maxDepth'],k);o['upper']=max(o['upper'],rr)
                elif k==12:
                    o['tooWide']+=1
                else:
                    st.extend((v,k+1) for v in split(P))
    for C in summaries.values():
        hi=C.pop('upper')
        C['upperDistanceBinMetres']=floorbin(hi) if hi else None
        scale=10**12
        rounded=isqrt(hi.numerator*scale**2//hi.denominator)+1
        assert Q((rounded-1)**2,scale**2)<=hi<Q(rounded**2,scale**2)
        C['upperDistancePicometreCeiling']=rounded if hi else None
        C['allStrictlyBelowEdgeWord']=C['tooWide']==0 and hi<tEdge**2
        C['rationalUpperBoundMetresSquaredSHA256']=sha256(str(hi).encode()).hexdigest()
    return {'nativeKnotPieces':n,'homogeneousDegreeBound':d,'modes':summaries}
