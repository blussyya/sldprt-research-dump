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

def plus(A,B):return tuple(x+y for x,y in zip(A,B))

def sub(A,B):return (A[0]-B[1],A[1]-B[0])

def mul(A,B):
    p=[a*b for a in A for b in B]
    return min(p),max(p)

def total(xs):
    return tuple(map(sum,zip(*xs)))

def gap(a,b):
    if a[0]>b[1]:return a[0]-b[1]
    if b[0]>a[1]:return b[0]-a[1]

def pow2(x):
    assert x>0
    p=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Q(2)**p:p-=1
    assert Q(2)**p<=x<Q(2)**(p+1)
    return (p,p+1)

r=json.load(sys.stdin)
old=json.loads(Path(sys.argv[1]).read_bytes())
out=[]
for f in r['selectedSheetRows']:
    raw=f.pop('temporaryFixed');u=int(raw['scale'])
    V=lambda a:tuple(Q(int(x),u) for x in a)
    A=V(raw['axis']);B=V(raw['base'])
    i,=[i for i,x in enumerate(A) if x];assert abs(A[i])==1
    transverse=[a for a in range(3) if a!=i]
    for e in f['rims']:
        g=e.pop('temporaryRing');points=[p.pop('temporaryPoint') for p in e['order']]
        if (f['frame'],e['edge']) not in {(26,25),(27,11)}:continue
        assert g and e['literalCircleOrthonormal']
        N=V(g['normal']); C=V(g['centre']); R=Q(int(g['radius']),u)
        assert all(N[k]==0 and C[k]==B[k] for k in transverse)
        assert abs(N[i])==1 and R>0
        CB=list(map(cell,C,g['centreZeroSigns'])); NB=list(map(cell,N,g['normalZeroSigns']))
        R2=sq(cell(R))
        es=[]
        for k,p in enumerate(points):
            PP=list(map(cell,V(p['words']),p['zeroSigns']))
            D=list(map(sub,PP,CB))
            T=total([sq(D[l]) for l in transverse])
            dot=total(list(map(mul,D,NB)))
            # Any unit-normal plane incidence has zero signed dot. Ambient length
            # equals geometric radius on the plane, regardless of normal tilt.
            unrestricted=plus(T,sq(D[i]))
            amin=min(abs(x) for x in NB[i]);assert NB[i][0]*NB[i][1]>0
            tangent=total([mul(D[l],NB[l]) for l in transverse])
            vertical=max(abs(x) for x in tangent)/amin
            axial=intersect(D[i],(-vertical,vertical))
            planar=plus(T,sq(axial)) if axial else None
            g0=gap(R2,unrestricted);g1=gap(R2,planar) if planar else None
            es.append(dict(fin=e['unlooped'] if k==0 else e['active'],vertex=e['order'][k]['vertex'],point=e['order'][k]['point'],
                           dotBoxStrictExclusion=not dot[0]<=0<=dot[1],unrestrictedRadialSquaredGapMetre2Bin=pow2(g0) if g0 else None,
                           planeConstrainedRadialSquaredGapMetre2Bin=pow2(g1) if g1 else None,
                           planeAxialBoxNonempty=axial is not None,
                           noLiteralCircleFamilyPoint=bool(g0 or g1 or axial is None or not dot[0]<=0<=dot[1])))
        out.append(dict(frame=f['frame'],expanded=f['expanded'],body=f['body'],face=f['face'],edge=e['edge'],circle=e['circle'],
                        transverseCentreZeros=[g['centreZeroSigns'][j] if not C[j] else None for j in transverse],
                        normalTransverseZeros=[g['normalZeroSigns'][j] for j in transverse],
                        pointChecks=es))
assert r==old and len(out)==2
assert {(x['frame'], x['edge'], e['fin']) for x in out for e in x['pointChecks']
        if e['noLiteralCircleFamilyPoint']}=={(26,25,27),(27,11,33)}
assert all(e['unrestrictedRadialSquaredGapMetre2Bin']==(-121,-120)
           for x in out for e in x['pointChecks'] if e['noLiteralCircleFamilyPoint'])
print(json.dumps(dict(file=r['h'],primary=r['primary'],stream=r['stream'],cases=out),sort_keys=True,separators=(',',':')))
