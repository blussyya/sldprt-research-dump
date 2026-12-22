from fractions import Fraction
from pathlib import Path
import json,struct,sys,collections

def value(h):return Fraction(struct.unpack('>d',bytes.fromhex(h))[0])
def vector(obj,k):return tuple(map(value,obj['vals'][k]))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[j]*b[k]-a[k]*b[j] for j,k in ((1,2),(2,0),(0,1)))
def sign(n):return (n>0)-(n<0)
def metre_bin(squared):
    if not squared:return None
    k=(squared.numerator.bit_length()-squared.denominator.bit_length())//2
    while Fraction(2)**(2*k)>squared:k-=1
    while Fraction(2)**(2*(k+1))<=squared:k+=1
    return k

C=collections.Counter(); R=[]
for row in json.load(sys.stdin):
    for e in row.get('rims',[]):
        if e.get('status')!='noDistinctOwnFinPointsOrSeparateFinCurve':continue
        prior='priorFrameExact' in e
        C['priorVertexless']+=prior; C['priorRefusals']+=e['exp2172']; C['overlap']+=prior and e['exp2172']
        r={k:row[k] for k in ('h','group','code','config','body','expanded','stream')}
        r.update({k:v for k,v in e.items() if k not in ('source','checkedUses')})
        outcomes=[]
        if 'source' in e:
            C['strictSingletonPair']+=1
            s=e['source']
            A,X,O=(vector(s,k) for k in ('normal','x_axis','centre'))
            frame=dot(A,A)==dot(X,X)==1 and not dot(A,X)
            C['exactUnitFrame']+=frame
            C['nonunitOrNonorthogonal']+=not frame
            Y=cross(A,X)
            radii=all(vector(s,k)[0]>0 for k in ('major_radius','minor_radius'))
            for f in e['checkedUses']:
                p=f['surface']
                if p['type']!='PLANE':continue
                n,v=(vector(p,k) for k in ('normal','pvec'))
                assert any(n) and any(A)
                center=dot(n,sub(O,v))
                raw=bool(radii and any(Y) and not center and not dot(n,X) and not dot(n,Y))
                geom=bool(radii and any(Y) and not center and not any(cross(n,A)))
                key='priorOrthogonal' if e.get('priorFrameExact') else 'newNonunit' if not frame else 'newUnit'
                k=metre_bin(center**2/dot(n,n))
                C[key+'PlaneTests']+=1
                C[key+'RawPlane']+=raw
                C[key+'NormalPlane']+=geom
                outcomes.append([f['face'],p['id'],frame,radii,sign(center),sign(dot(n,X)),sign(dot(n,Y)),bool(any(cross(n,A))),raw,geom,k])
        r['planes']=outcomes;R.append(r)
assert C['priorRefusals']==13 and C['priorVertexless']==20
print(json.dumps(dict(counts=C,rows=R),sort_keys=True,separators=(',',':')))
