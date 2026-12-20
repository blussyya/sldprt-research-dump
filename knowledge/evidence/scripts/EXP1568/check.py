"""Exact finite-span support identities for a direct 3D B_CURVE carrier."""
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from math import comb,isqrt
import sys

def vr(x):return list(map(F,x))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sc(v,t):return [x*t for x in v]
def add(a,b):return [x+y for x,y in zip(a,b)]
def dist2(a,b):d=sub(a,b);return dot(d,d)
def project(a):
    assert a[3]>0
    return [t/a[3] for t in a[:3]]
def name(a):return [a.numerator,a.denominator]

@lru_cache(maxsize=None)
def transform(d):
    pts=[F(k+1,d+2) for k in range(d+1)]
    M=[[comb(d,i)*x**i*(1-x)**(d-i) for i in range(d+1)]+[F(k==j)for j in range(d+1)]for k,x in enumerate(pts)]
    for j in range(d+1):
        k=next(k for k in range(j,d+1) if M[k][j])
        M[k],M[j]=M[j],M[k]
        t=M[j][j];M[j]=[z/t for z in M[j]]
        for k in range(d+1):
            if k!=j:M[k]=sub(M[k],sc(M[j],M[k][j]))
    return pts,[q[d+1:] for q in M]

def de_boor(u,k,d,K,C):
    D=[v[:] for v in C[k-d:k+1]]
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            i=k-d+j
            den=K[i+d-r+1]-K[i]
            assert den>0
            a=(u-K[i])/den
            D[j]=add(sc(D[j-1],1-a),sc(D[j],a))
    return D[-1]

def bezier(a,b,k,d,K,C):
    X,M=transform(d)
    ys=[de_boor(a+(b-a)*x,k,d,K,C) for x in X]
    R=[[dot(v,col) for col in zip(*ys)] for v in M]
    u=F(1,2)
    test=[dot([comb(d,j)*u**j*(1-u)**(d-j) for j in range(d+1)],col)for col in zip(*R)]
    assert test==de_boor((a+b)/2,k,d,K,C)
    return R

def product(A,B):
    d,e=len(A)-1,len(B)-1
    return [sum(A[i]*B[k-i]*F(comb(d,i)*comb(e,k-i),comb(d+e,k)) for i in range(max(0,k-e),min(d,k)+1))for k in range(d+e+1)]

def support(P,r):
    s=r['signature']
    if s is None:return None
    A,O=vr(s['a']),vr(s['p']);D=dot(A,A)
    if not D:return 'invalid nominal support'
    points=[sub(x[:3],sc(O,x[3])) for x in P]
    if r['type']=='PLANE':return all(dot(x,A)==0 for x in points)
    z=F(s['r'])
    if z<=0:return 'invalid nominal support'
    W=[x[3]for x in P];c=[cross(x,A) for x in points]
    L=[sum(x) for x in zip(*(product(a,a) for a in zip(*c)))]
    return L==[z*z*D*x for x in product(W,W)]

def bisect(a,t=F(1,2)):
    H=[a]
    while len(H[-1])>1:
        H.append([add(sc(x,1-t),sc(y,t)) for x,y in zip(H[-1],H[-1][1:])])
    return [q[0]for q in H],[q[-1]for q in reversed(H)]
def evalb(a,t):
    return bisect(a,t)[0][-1]
def parts(a,n):
    if not n:return [a]
    x,y=bisect(a)
    return parts(x,n-1)+parts(y,n-1)
def squash(X):
    return [z for x in X for z in x]
def floor(a):return a.numerator//a.denominator
def ceil(a):return -floor(-a)
def rt(q,scale=10**27):
    z=q*scale*scale;t=isqrt(floor(z))
    return F(t,scale),F(t if t*t==z else t+1,scale)
def abserr(t,R,scale=10**21):
    a,b=rt(t)
    L=0 if a<=R<=b else min(abs(a-R),abs(b-R))
    U=max(abs(a-R),abs(b-R))
    return [floor(L*scale),ceil(U*scale)]
def cylinder_piece(B,s):
    A,P,R=vr(s['a']),vr(s['p']),F(s['r']);K=dot(A,A)
    W=[x[3]for x in B]
    D=[cross(sub(x[:3],sc(P,x[3])),A)for x in B]
    B0=[sum(z)for z in zip(*(product(c,c)for c in zip(*D)))]
    B1=[K*x for x in product(W,W)]
    assert min(B1)>0
    Z=[a/b for a,b in zip(B0,B1)]
    return Z,min(Z),max(Z),R
def cyl_at(x,s):
    y=project(x);P,A=vr(s['p']),vr(s['a'])
    u=cross(sub(y,P),A)
    return dot(u,u)/dot(A,A)
def circs(q,prev):
    c=q['c'];d,n,j=c['degree'],c['nc'],c['dim']
    assert c['rat'] and j==4 and not c['periodic'] and len(c['xyz'])==n*j
    H=[vr(c['xyz'][i:i+j])for i in range(0,n*j,j)]
    K=[F(u)for u,m in zip(c['knots'],c['mult'])for _ in range(m)]
    if 'rationalParameters' in prev:
        a=F(*prev['rationalParameters']['start'][0]);b=F(*prev['rationalParameters']['end'][0])
        alo=ahi=a;blo=bhi=b;algebraic=False
    else:
        (eb,ee)=prev['uBounds']
        (alo,ahi)=[F(*z)for z in eb];(blo,bhi)=[F(*z)for z in ee]
        assert alo<ahi and blo==bhi
        algebraic=True
    assert K[d]<=alo<=ahi<blo<=bhi<=K[n]
    cylinder=next(x for x in q['fs']if x['type']=='CYLINDER')
    surface=next(x for x in q['fs']if x['type']=='B_SURFACE')
    A=vr(cylinder['signature']['a']);R=F(cylinder['signature']['r'])
    assert any(A) and R>0
    # Power identities on each occupied span, tighter outward ratio hulls on subspans.
    U=[];I=[];exact=[];part=[]
    for k in range(d,n):
        a=max(alo,K[k]);b=min(bhi,K[k+1])
        if a>=b:continue
        B=bezier(a,b,k,d,K,H)
        assert all(x[3]>0 for x in B)
        Z,m,M,r=cylinder_piece(B,cylinder['signature'])
        exact.append(all(x==R*R for x in Z))
        for P in parts(B,2):
            _,lo,hi,_=cylinder_piece(P,cylinder['signature'])
            U.append(max(abserr(lo,R)[1],abserr(hi,R)[1]))
        m=max(a,ahi);n0=min(b,blo)
        if m<n0:
            w=(m+n0)/2;x=de_boor(w,k,d,K,H);r0=cyl_at(x,cylinder['signature'])
            I.append((abserr(r0,R)[0],w,r0-R*R))
        part.append((k,a,b))
    assert U and I and len(part)==len(exact)
    witness=max(I)
    assert witness[2]!=0
    return (H,K,alo,ahi,blo,bhi,algebraic,surface,cylinder,
        {'occupiedSpans':len(part),'exactCylinderOnAllSpans':all(exact),'exactCylinderSpanCount':sum(exact),
         'cylinderDistanceUpperZm':max(U),'nonzeroWitnessLowerZm':witness[0],'witnessParameter':name(witness[1]),
         'witnessSquaredRadiusMinusLiteralRadiusSquared':name(witness[2]),'outerBoundsRetainIsolatedRoot':algebraic})

def bsurface_rows(s):
    u,v=s['grid'];a,b=s['degree'];D=s['dim'];assert s['rational'] and D==4
    P=[vr(s['controls'][k:k+D])for k in range(0,len(s['controls']),D)]
    assert len(P)==u*v and all(x[3]>0 for x in P)
    return u,v,P
def boundary_identity(q,H,s):
    u,v,P=bsurface_rows(s)
    K=q['c'];d=K['degree']
    cor=[]
    rows=[(0,0,1,P[:v]),(0,1,1,P[-v:]),(1,0,0,P[0::v]),(1,1,0,P[v-1::v])]
    for axis,end,other,ctrl in rows:
        m,t=s['knots'][axis];qm,qt=s['knots'][other]
        clamped=m[0]==s['degree'][axis]+1 and m[-1]==s['degree'][axis]+1
        if clamped and s['degree'][other]==d and ctrl==H and qm==K['mult'] and vr(qt)==vr(K['knots']):
            cor.append({'fixedAxis':'u' if axis==0 else 'v','domainEnd':'upper' if end else 'lower',
                        'fixedValue':name(F(t[-1 if end else 0])),'sameHomogeneousControls':len(H),'knotsAndMultiplicitiesExact':True})
    return cor
def exact_straight_spline_image(q,H,K,a0,a1,b0,b1,s,algebraic):
    u,v,P=bsurface_rows(s)
    (um,uk),(vm,vk)=s['knots'];Du,Dv=s['degree'];D=q['c']['degree']
    assert len(H)==D+1 and vm==[Dv+1,Dv+1] and v==Dv+1
    assert um[0]==Du+1 and len(set(K))==2 and K.count(K[0])==K.count(K[-1])==D+1
    Q=P[:v]
    assert all(x[3]==1 for x in H+Q)
    assert all(x[0]==H[0][0] and x[2]==H[0][2] for x in H+Q)
    ys=[x[1]for x in H];vs=[x[1]for x in Q]
    def strictdown(a):return all(x>y for x,y in zip(a,a[1:]))
    assert strictdown(ys) and strictdown(vs)
    def y(t):
        return ev_scalar(ys,(t-K[0])/(K[-1]-K[0]))
    Y0,Y1=[F(x[1]) for x in q['vr']]
    assert algebraic and a0<a1 and b0==b1
    assert y(a0)>Y0>y(a1) and Y1==y(b0) and Y0>Y1
    assert all(F(x[0])==H[0][0] and F(x[2])==H[0][2] for x in q['vr'])
    assert vs[0]>Y0>Y1>vs[-1]
    # A strictly decreasing boundary y has exactly one source-v value for each cut y.
    return {'fixedAxis':'u','domainEnd':'lower','fixedValue':name(F(uk[0])),
            'sourceCurveKind':'rational basis with unit weights, exact straight locus',
            'sharedConstantDyadicCoordinates':[0,2],'unitWeightsBoth':True,'strictCommonCoordinate':1,
            'bothStrictlyDecreasing':True,'actualCutStrictlyInsideBoundaryImage':True,
            'higherDegreeStartPreservedByBracket':True,'finiteStartExactMembershipByUniqueMonotoneRoot':True,
            'finiteEndExactMembership':True,'identicalParameterizationClaimed':False}
def ev_scalar(A,t):
    q=A
    while len(q)>1:q=[(1-t)*a+t*b for a,b in zip(q,q[1:])]
    return q[0]
Q=json.load(sys.stdin)
P={(p['h'],p['config'],p['edge']):p for p in json.load(open(sys.argv[1]))['rows']if p['result'].startswith('unique proper')}
out=[]
for q in Q:
    p=P.pop((q['h'],q['config'],q['edge']));assert p['basis']==q['basis'] and p['inputDigest']==hashlib.sha256(json.dumps([q['c']['degree'],q['c']['dim'],q['c']['rat'],q['c']['xyz'],q['c']['knots'],q['c']['mult'],q['params']],separators=(',',':')).encode()).hexdigest()
    H,K,a0,a1,b0,b1,algebraic,face,cyl,cert=circs(q,p)
    r={k:q[k]for k in ('h','config','edge','basis')}
    s=face['signature']
    r.update(splineSurface=face['surface'],splineFace=face['face'],splineFin=face['fin'],cylinderSurface=cyl['surface'],cylinderFace=cyl['face'],cylinderFin=cyl['fin'],rawCylinder=cyl['rawSurface'],rawSpline=face['rawSurface'],body=cyl['body'],cylinderProof=cert,
             splineBoundaries=boundary_identity(q,H,s),exactCut={k:p[k]for k in ('rationalParameters','uBounds','higherDegreeEndpointCertificates')if k in p})
    if not r['splineBoundaries']:
        assert q['edge']==1419
        r['splineImageIdentity']=exact_straight_spline_image(q,H,K,a0,a1,b0,b1,s,algebraic)
    out.append(r)
assert len(out)==5 and not P
print(json.dumps(out,sort_keys=True,separators=(',',':')))

