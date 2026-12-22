import sys,json,math
from pathlib import Path
s=Path(sys.argv[1]);p=s/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'))
row,=json.load(sys.stdin);assert row['edge']==3295
plane,=[f for f in row['sides'] if 'input' in f]
p0=plane['input']
assert not any(p0['flags'])
axis,uv,(O,N,X,Y,J)=plane_inputs(p0)
assert X==J and inner(N,N)>0 and inner(X,X)>0
lo,hi=[F(t)[0] for t in p0['p']]
d,n,K,_,_=axis
assert d==2 and K[d]==lo<hi==K[n]
def fixed(v):return (v,v)
def box(v):
    x=float(v);assert math.isfinite(x) and Q(x)==v
    return ((v+Q(math.nextafter(x,-math.inf)))/2,(v+Q(math.nextafter(x,math.inf)))/2)
def plus(a,b):return (a[0]+b[0],a[1]+b[1])
def minus(a,b):return (a[0]-b[1],a[1]-b[0])
def times(a,b):
    z=[x*y for x in a for y in b];return (min(z),max(z))
def div(a,b):
    assert b[0]>0
    return times(a,(1/b[1],1/b[0]))
def mag(x):return max(map(abs,x))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def crossbox(a,b):return tuple(minus(times(a[i-2],b[i-1]),times(a[i-1],b[i-2])) for i in range(3))
def delta(B,x):return mag(minus(B,fixed(x)))
KB=list(map(box,K))
assert all(KB[i][1]<KB[i+1][0] for i in range(len(K)-1) if K[i]<K[i+1])
L,H=map(box,(lo,hi));assert L[0]<K[d] and K[n]<H[1] and L[1]<H[0]
assert L[0]<(L[0]+lo)/2<lo and hi<(H[1]+hi)/2<H[1]
pieces=[]
for i in range(d,n):
    l,h=max(lo,K[i]),min(hi,K[i+1])
    if l>=h:continue
    assert K[i]<K[i+1]
    if l==lo:assert L[1]<KB[i+1][0] and l==K[i]
    if h==hi:assert KB[i][1]<H[0] and h==K[i+1]
    assert l==lo or l==K[i]
    assert h==hi or h==K[i+1]
    a,b=L if l==lo else KB[i],H if h==hi else KB[i+1]
    assert a[1]<b[0]
    pieces.append((i,l,h,a,b))
assert len(pieces)==2 and pieces[0][2]==pieces[1][1] and K.count(pieces[0][2])<=d
C=F(p0['C']);assert len(C)==2*n
O1,N1,X1=[[box(t) for t in x] for x in (O,N,X)]
Y1=crossbox(N1,X1)
from math import isqrt
out=[]
for i,l,h,a,b in pieces:
    ctrl=[C[2*j:2*j+2] for j in range(i-d,i+1)]
    E=[[delta(box(x),x) for x in p]for p in ctrl]
    ran=[max(v)-min(v) for v in zip(*ctrl)]
    uvmax=[max(map(abs,v)) for v in zip(*ctrl)]
    for r in range(1,d+1):
        for j in range(d,r-1,-1):
            k=i-d+j;m=i+1+j-r
            denom=minus(KB[m],KB[k]);assert denom[0]>0
            d0=K[m]-K[k];assert d0>0
            err=max(delta(div(minus(T,KB[k]),denom),(t-K[k])/d0) for T,t in ((a,l),(b,h)))
            # Convex propagation requires the true alpha lies in [0,1],
            # proved by occupied corresponding knot interval and knot ordering.
            assert K[k]<=K[i] and K[i+1]<=K[m]
            E[j]=[max(x,y)+err*z for x,y,z in zip(E[j-1],E[j],ran)]
    bounds=[]
    for j in range(3):
        # Perturbed image minus literal image: frame difference times unchanged UV,
        # plus perturbed axes times UV perturbation, and origin difference.
        e=delta(O1[j],O[j])
        e+=uvmax[0]*delta(X1[j],X[j])+uvmax[1]*delta(Y1[j],Y[j])
        e+=E[-1][0]*mag(X1[j])+E[-1][1]*mag(Y1[j])
        bounds.append(e)
    sq=sum(v*v for v in bounds);z=isqrt(sq.numerator*10**36//sq.denominator)+1
    assert sq<Q(z,10**18)**2
    # Exact control: with the literal words fixed, q=1/3 is in the checked cell.
    q=Q(1,3);p=uv((1-q)*l+q*h)
    assert p and all(abs(x)<=k for x,k in zip(p,uvmax))
    out.append(dict(span=i,upperAttometres=z))
print(json.dumps(dict(edge=row['edge'],frame=row['frame'],plane=plane['surface'],pieces=out,
    wholeRawAffineTraceUpperAttometres=max(q['upperAttometres'] for q in out),
    includesOriginNormalReferenceAndUVControlsKnotsTrim=True,
    chartQualification="conditional on perturbed trim endpoints inside the perturbed basis domain",rawStoredTrimEqualsBothBasisBounds=True,unconditionalIndependentCellsAdmitOutOfDomain=True,chart="O+u*X+v*(N cross X)",zeroCellsWidened=True,normalizedChartNotTested=True),sort_keys=True))
