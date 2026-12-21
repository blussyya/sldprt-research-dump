from collections import Counter
from fractions import Fraction as F
import json
import math
import struct
import sys

def words(s):
    q=[x for x, in struct.iter_unpack('>d',bytes.fromhex(s))]
    assert all(math.isfinite(x) and x!=-3.14158e13 for x in q)
    return tuple(F(x) for x in q)
def add(a,b):return tuple(x+y for x,y in zip(a,b,strict=True))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def scale(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def to_bin(q):
    assert q>=0
    if not q:return None
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-(q<F(2)**k)
def enc(x):
    n=abs(x.numerator);d=x.denominator
    dyadic=d&(d-1)==0
    if not n:
        exact=True
    elif not dyadic:
        exact=False
    else:
        shift=(n&-n).bit_length()-1
        significant=(n>>shift).bit_length()
        low=shift-(d.bit_length()-1)
        high=low+significant-1
        exact=significant<=53 and low>=-1074 and high<=1023
    try:
        w=float(x)
        assert exact==(math.isfinite(w) and F(w)==x)
    except OverflowError:
        assert not exact
    return dyadic,exact,d.bit_length()

source=json.load(sys.stdin)
t=Counter();groups={}
for f in source:
    stats=groups.setdefault(f['group'],Counter())
    stats[f['status']]+=1;t[f['status']]+=1
    if f['status']!='completePrimary':continue
    t.update(f['counters']);stats.update(f['counters'])
    stats['withOwnedApexRole']+=bool(f['apex'])
    t['withOwnedApexRole']+=bool(f['apex'])
rows=[];control=Counter();codes=Counter()
for f in source:
    for v in f.get('apex',[]):
        g=v['geom'];O=words(g['pvec']);A=words(g['axis']);X=words(g['x_axis'])
        r,=words(g['radius']);s,=words(g['sin_half_angle']);c,=words(g['cos_half_angle'])
        P=words(v['xyz']);U=dot(A,A)
        t['ownedIsolatedCONELoops']+=1
        old={k:z for k,z in v.items() if k not in ('geom','xyz')}
        old={**old,'h':f['h'],'code':f['code'],'config':f['config'],'group':f['group'],'control':f['control'],
             'streamHash':f['stream'],'frameHash':f['expanded'],
             'literalUnitOrthogonalFrame':U==dot(X,X)==1 and dot(A,X)==0}
        if U!=1 or not s or c<=0 or r<0:
            t['unsupportedExactApexFrame']+=1
            rows.append(dict(old,classification='frameRefused'))
            continue
        t['exactAxisEquationEvaluated']+=1
        codes[(f['group'],f['code'])]+=1
        apex=add(O,scale(A,-r*c/s))
        D=sub(P,O);h=dot(D,A);rad=cross(D,A);rad2=dot(rad,rad)
        assert rad2==dot(D,D)-h*h
        radiusNumerator=r*c+h*s
        on=radiusNumerator>=0 and c*c*rad2==radiusNumerator*radiusNumerator
        match=P==apex
        assert match==(radiusNumerator==rad2==0)
        dt=tuple(enc(x)for x in apex)
        count='dyadicBinary64' if all(x[1] for x in dt) else 'nonDyadic' if any(not x[0]for x in dt) else 'dyadicNotBinary64'
        t[count]+=1
        t['exactStoredApex']+=match
        t['storedPointOnLiteralCone']+=on
        t['storedDiffersButApexRepresentable']+=not match and count=='dyadicBinary64'
        if f['control']:
            control[f['control']+('_matches' if match else '_differs')]+=1
        dt0=sub(P,apex)
        if r>0:
            wrong=add(O,scale(A,r*c/s))
            t['wrongSlopeSignAlsoEqualsPoint']+=P==wrong
        rows.append(dict(old,classification=count,representableCoordinateProofs=dt,storedPointEqualApex=match,storedPointOnLiteralCone=on,
                         distanceSquaredDyadicBin=to_bin(dot(dt0,dt0))))
assert control['priorExactCone_matches']==3 and control['priorRefusal_differs']==3
print(json.dumps(dict(counts=t,groups=groups,controls=control,
                      completeStatuses=[[r['h'],r['group'],r['code'],r['status']] for r in source],
                      admittedCodes=[[k,n,v]for(k,n),v in sorted(codes.items())],
                      ownedApex=rows),sort_keys=True,separators=(',',':')))
