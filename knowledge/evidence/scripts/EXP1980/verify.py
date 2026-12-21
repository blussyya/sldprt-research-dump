"""Check literal carrier pairs with exact dyadic inputs and outward square-root bounds."""
from fractions import Fraction as F
import json
import lzma
import math
from pathlib import Path
import struct
import sys

mode,scripts,infile= sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])

def raw(s):
    b=bytes.fromhex(s)
    v=struct.unpack('>'+'d'*(len(b)//8),b)
    assert all(math.isfinite(x) for x in v)
    return tuple(F(x) for x in v)

def one(t,k):
    v=raw(t['words'][k]);assert len(v)==1;return v[0]

def vec(t,k):
    v=raw(t['words'][k]);assert len(v)==3;return v

def sub(x,y):return tuple(a-b for a,b in zip(x,y))
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def norm(x):return dot(x,x)

def sqrt(x):
    assert x>=0
    q=1<<180
    n=math.isqrt(x.numerator*q*q//x.denominator)
    lo,hi=F(n,q),F(n+1,q)
    return (lo,lo) if lo*lo==x else (lo,hi)

def interval(lo,hi):
    assert lo<=hi
    return lo,hi

def add(a,b):return a[0]+b[0],a[1]+b[1]
def neg(a):return -a[1],-a[0]
def mul(a,b):return min(x*y for x in a for y in b),max(x*y for x in a for y in b)
def divide(a,b):
    assert b[0]>0
    return mul(a,(1/b[1],1/b[0]))

def cell(q):
    x=float(q);assert F(x)==q
    return ((F(math.nextafter(x,-math.inf))+q)/2,(F(math.nextafter(x,math.inf))+q)/2)

def compare(q,it):
    a,b=cell(q)
    return 'inside' if a<it[0]<=it[1]<b else 'outside' if it[1]<a or it[0]>b else 'overlap'

def expo(q):
    if q==0:return None
    q=abs(q)
    a=q.numerator.bit_length()-q.denominator.bit_length()
    while q<F(2)**a:a-=1
    return a

def bound(i):
    return [(-1 if x<0 else 1 if x>0 else 0,expo(x))for x in i]

def controls(it,r,other):
    return {k:compare(v,it) for k,v in [('own',r),('oppositeSign',-r),('swapped',other),('swappedOpposite',-other)]}

def cone(a,b,r,other):
    if a['sense']!=b['sense'] or any(a['words'][k]!=b['words'][k]for k in ('axis','x_axis','sin_half_angle','cos_half_angle')):
        return {'state':'differentAxisAngleOrSense'}
    A=vec(a,'axis');X=vec(a,'x_axis')
    e=sub(vec(b,'pvec'),vec(a,'pvec'))
    q=norm(A);z=dot(e,A);off2=norm(e)-z*z/q
    assert q>0 and off2>=0
    t=divide((z,z),sqrt(q))
    c,s=one(a,'cos_half_angle'),one(a,'sin_half_angle')
    assert c>0 and s>0
    r0,r1=one(a,'radius'),one(b,'radius')
    transverse=sqrt(off2)
    sig=-1 if a['sense']=='-' else 1
    rows=[]
    for label,sign in [('publishedMinusV',1),('archivePlusZ',-1)]:
        # Evaluate the meridian functional on the derived carrier's
        # circular reference, allowing its complete transverse axis shift.
        d=add(((r1-r0)*c,(r1-r0)*c),mul(t,(sign*s,sign*s)))
        d0=transverse[1]*c
        it=divide(add(d,(-d0,d0)),sqrt(s*s+c*c))
        if sig<0:it=neg(it)
        rows.append([label, controls(it,r,other),bound(add(it,(-r,-r)))])
    return {'state':'sharedLiteralDirectionsNotCoaxial' if off2 else 'coaxialCandidates',
            'axisUnitLiteral':q==1,'xUnitLiteral':norm(X)==1,'angleUnitLiteral':s*s+c*c==1,
            'transverseAxisSeparationBounds':bound(transverse),'meridianControls':rows}

def cylinder(a,b,r,other):
    if a['sense']!=b['sense'] or any(a['words'][k]!=b['words'][k]for k in ('pvec','axis','x_axis')):
        return {'state':'differentLiteralOriginDirectionsOrSense'}
    A=vec(a,'axis');X=vec(a,'x_axis')
    q=norm(A);u=norm(X)-dot(A,X)**2/q
    assert q>0 and u>0
    # The raw authored frame is unchanged. Orthogonal projection removes
    # the free axial coordinate, not a change of the underlying surface.
    # In the radial plane the two singular values are the norms of
    # projected X and the literal A cross X.
    Q=interval(sqrt(min(u,u*q))[0],sqrt(max(u,u*q))[1])
    r0,r1=one(a,'radius'),one(b,'radius');assert min(r0,r1)>0
    sig=-1 if a['sense']=='-' else 1
    signed=sig*(r1-r0)
    distance=mul((signed,signed),Q)
    c0,c1=cell(r0),cell(r1)
    lo=max(c0[0],c1[0]-sig*r)
    hi=min(c0[1],c1[1]-sig*r)
    # A strict nonempty interval supplies an existential latent radius pair
    # with the required coefficient difference. It is not an exact fit of
    # the saved radii or authority to modify them.
    latent=lo<hi and compare(r,mul((r,r),Q))=='inside'
    return {'state':'literalMatchedFrames','radiusDifferenceExact':signed==r,
       'axisUnitLiteral':q==1,'projectedXUnitLiteral':u==1,'authoredOrthogonal':dot(A,X)==0,
       'wholeDistanceCellControls':controls(distance,r,other),
       'wholeDistanceResidual':bound(add(distance,(-r,-r))),
       'latentRadiusCellsCompatible':latent}

old={}
with lzma.open(scripts/'EXP1974'/('original-proof.json.xz' if mode=='original' else 'net-proof.json.xz'),'rt') as f:
    for p in json.load(f):
        b=p['blends']
        ext=b.get('extras',[]) if isinstance(b,dict) else b
        ids={q[3] for q in ext if q[4]=='localBlend.rollingBallTypeCode'}
        if ids:old[p['h'],p['stream'],p['frame']]=p['expandedDigest'],ids
out=[]
for f in json.loads(infile.read_bytes()):
    selected=f['selected']
    if not selected:continue
    prior,ids=old.pop((f['h'],f['stream'],f['frame']))
    assert prior==f['expandedDigest'] and ids=={q['blend']for q in selected}
    stored=[]
    for q in selected:
        r=raw(q['rangeWords']);assert len(r)==2
        D={p['id']:p for p in q['children']}
        pair=[]
        for j,k in enumerate(q['supports']):
            a=D[k];cand=[]
            for peer in q['spineSupports'] or []:
                b=D[peer]
                if b['kind']!=a['kind']:continue
                fn={'CONE':cone,'CYLINDER':cylinder}.get(a['kind'])
                if fn:cand.append([peer,fn(a,b,r[j],r[1-j])])
            pair.append([k,a['kind'],a['sense'],cand])
        stored.append(dict(blend=q['blend'],rangeAt=q['rangeAt'],sameStoredRange=r[0]==r[1],
           spine=q['spine']['id'],spineKind=q['spine']['kind'],chartCandidates=q['chart']['n']if q['chart']else None,sides=pair))
    out.append(dict(h=f['h'],stream=f['stream'],frame=f['frame'],code=f['code'],config=f['config'],
       digest=f['expandedDigest'],blends=stored))
assert not old
print(json.dumps(out,sort_keys=True,separators=(',',':')))
