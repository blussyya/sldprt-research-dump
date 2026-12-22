import json, math, sys
from fractions import Fraction as Q
from pathlib import Path

def cell(a, signzero=None):
    f=float(a)
    assert Q(f)==a
    if not a:
        d=Q(1,2**1075)
        return (-d,Q(0)) if signzero=='-' else (Q(0),d) if signzero=='+' else (-d,d)
    return tuple((a+Q(math.nextafter(f,e)))/2 for e in (-math.inf,math.inf))

def intersect(*xs):
    l=max(x[0] for x in xs);h=min(x[1] for x in xs)
    return (l,h) if l<=h else None

def sq(I):
    a,b=I
    return (min(a*a,b*b) if a*b>0 else Q(0), max(a*a,b*b))

def minus(I,x):return tuple(y-x for y in I)
def plus(A,B):return tuple(x+y for x,y in zip(A,B))
def side(x,I):return -1 if x<I[0] else 1 if x>I[1] else 0
def status(x,I):return ('excluded below' if side(x,I)<0 else 'excluded above' if side(x,I)>0
                        else 'strict interior' if I[0]<x<I[1] else 'closed bound only')

def sqrt_bounds(x):
    d=2**180
    y=math.isqrt((x*d*d).__floor__())
    return Q(y,d),Q(y+1,d)

def radial_gap(R,D):
    l,h=sqrt_bounds(D[0]),sqrt_bounds(D[1])
    if sq(R)[0]>D[1]:a,b=R[0]-h[1],R[0]-h[0]
    elif D[0]>sq(R)[1]:a,b=l[0]-R[1],l[1]-R[1]
    else:return None
    assert 0<a<=b
    d=10**21
    return [(a*d).__floor__(),(b*d).__ceil__()]

def sign(x):return (x>0)-(x<0)

def algebraic_sign(a,b,x):
    # Sign of a+b*sqrt(x) without approximating the square root.
    assert x>=0
    if not b or not x:return sign(a)
    if not a or sign(a)==sign(b):return sign(b)
    return sign(a)*sign(a*a-b*b*x)

def joint(zz,rr,O,M,m):
    if zz is None or rr is None:return 'no common axial or radial endpoint range'
    assert rr[0]>0
    dz=sq(minus(zz,O))
    m2=M*M
    a,b=rr
    rmin=min(max(m2,a),b)
    # The upper radius contribution is attained at an endpoint.
    lo=algebraic_sign(rmin+m2+dz[0]-m*m,-2*M,rmin)
    hi=[algebraic_sign(v+m2+dz[1]-m*m,-2*M,v) for v in rr]
    if lo>0:return 'source profile level below attained minimum'
    if max(hi)<0:return 'source profile level above attained maximum'
    return 'strict interior' if lo<0<max(hi) else 'closed bound only'


r=json.load(sys.stdin)
old=json.loads(Path(sys.argv[1]).read_bytes())
out=[]
for f in r['selectedSheetRows']:
    raw=f.pop('temporaryFixed');u=int(raw['scale'])
    V=lambda a:tuple(Q(int(x),u) for x in a)
    A=V(raw['axis']);B=V(raw['base'])
    i,=[i for i,x in enumerate(A) if x];assert abs(A[i])==1
    j,k=[a for a in range(3) if a!=i]
    O=B[i]+A[i]*Q(int(raw['centralAxial']),u*u)
    M=Q(int(raw['torusMajorScaled']),u*u)
    m=Q(int(raw['profileRadius']),u)
    for e in f['rims']:
        g=e.pop('temporaryRing');points=[p.pop('temporaryPoint') for p in e['order']]
        if not g:continue
        C=V(g['centre']);R=Q(int(g['radius']),u)
        assert C[j]==B[j] and C[k]==B[k] and 0<R<M+m and M>m>0
        Rbox=cell(R); Zbox=cell(C[i],g["centreZeroSigns"][i]); assert Rbox[0]>0
        fixed=plus(sq(minus(Rbox,M)),sq((C[i]-O,C[i]-O)))
        free=plus(sq(minus(Rbox,M)),sq(minus(Zbox,O)))
        point_test=[]
        for PP in points:
            P=V(PP['words']); cells=[cell(x,z) for x,z in zip(P,PP['zeroSigns'])]
            I=intersect(Zbox,cells[i])
            D=plus(sq(minus(cells[j],B[j])),sq(minus(cells[k],B[k])))
            # A common cylindrical radius must be in both the circle and transverse point boxes.
            J=intersect(sq(Rbox),D)
            point_test.append((I,J,radial_gap(Rbox,D)))
        I=intersect(Zbox,*[q[0] for q in point_test]) if all(q[0] for q in point_test) else None
        J=intersect(sq(Rbox),*[q[1] for q in point_test]) if all(q[1] for q in point_test) else None
        ep=[{'axialCellOverlap':a is not None,'radialSquaredCellOverlap':b is not None,
             'minimumRadialGapBoundsTimes1e21Metres':gap} for a,b,gap in point_test]
        out.append(dict(frame=f['frame'],expanded=f['expanded'],body=f['body'],face=f['face'],
                        edge=e['edge'],circle=e['circle'],fixedCentreRadiusCell=status(m*m,fixed),
                        axialCentreAndRadiusCells=status(m*m,free),literalCircleOrthonormal=e['literalCircleOrthonormal'],
                        normalUnit=g['normalUnit'],xAxisUnit=g['xAxisUnit'],endpointNecessaryBoxes=ep,
                        jointCircleAndBothEndpointCells=joint(I,J,O,M,m),commonEndpointAxialBox=I is not None,
                        commonEndpointRadialSquaredBox=J is not None))
assert r==old
assert len(out)==8
print(json.dumps(dict(file=r['h'],stream=r['stream'],primary=r['primary'],cases=out),sort_keys=True,separators=(',',':')))
