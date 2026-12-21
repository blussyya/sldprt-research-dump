import json,sys,struct
from fractions import Fraction as Q
from math import nextafter,inf,isfinite

def val(w):return Q(struct.unpack('>d',bytes.fromhex(w))[0])
def vec(a):return tuple(map(val,a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def subtract(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def cell(w):
    x=struct.unpack('>d',bytes.fromhex(w))[0];a=nextafter(x,-inf);b=nextafter(x,inf)
    assert isfinite(a) and isfinite(b)
    e=not int(w[-1],16)&1
    return ((Q(a)+Q(x))/2,(Q(b)+Q(x))/2,e)
def rnte(x,w):
    a,b,e=cell(w)
    if not a<=x<=b:return False
    # Signed-zero cells are restricted to their own side.
    if val(w)==0 and x and (x<0)!=bool(int(w[0],16)&8):return False
    return a<x<b or e
old,geom,rim,face=map(lambda x:json.load(open(x)),sys.argv[1:])
q,=json.load(sys.stdin);f,=q['frames']
data=f.pop('planeCells');f0=f.pop('oppositeFace');r=f.pop('rim');u=f.pop('geometry')
anchor=dict(h=q['h'],stream=f['streamDigest'],expanded=f['expandedDigest'])
assert q in old and dict(**anchor,code=q['code'],geometry=u) in geom
assert dict(**anchor,**r)==rim and dict(**anchor,**f0)==face
normal=vec(data['normal']);origin=vec(data['origin']);ring=vec(data['ringCentre'])
ids=[i for i,x in enumerate(normal) if x]
assert len(ids)==1
i=ids[0]
xs=[vec(x) for _,x in data['points']]
assert len(set(a[i] for a in xs))==1 and ring[i]==origin[i]
assert not any(cross(normal,vec(data['ringNormal']))) and dot(normal,vec(data['ringAxis']))==0
pointWords={x[i] for _,x in data['points']};assert len(pointWords)==1
word,=pointWords
p0,p1,pe=cell(word)
o0,o1,oe=cell(data['origin'][i])
r0,r1,re=cell(data['ringCentre'][i])
lo=max(p0,o0,r0);hi=min(p1,o1,r1)
touch=lo==hi
matches=[]
for n,v,o,owners in data['planes']:
    N=vec(v);O=vec(o)
    if not any(N) or any(cross(N,normal)):continue
    if dot(N,subtract(xs[0],O))==0:
        assert all(dot(N,subtract(p,O))==0 for p in xs)
        matches.append([n,owners])
def mul(a,b):
    v=[x*y for x in a for y in b]
    return min(v),max(v)
def diff(a,b):return a[0]-b[1],a[1]-b[0]
def interval(a):return tuple(cell(w)[:2] for w in a)
def dotrange(axis,x,y):
    rs=[mul(n,diff(p,o)) for n,p,o in zip(axis,x,y)]
    return tuple(sum(v[i] for v in rs) for i in range(2))
def pow2(x):
    assert x>0
    k=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Q(2)**k:k-=1
    assert Q(2)**k<=x<Q(2)**(k+1)
    return k
axis=interval(data['normal'])
origins=interval(data['origin']);rc=interval(data['ringCentre'])
bounds={}
for key,y in [('planeOrigin',origins),('ringCentre',rc)]:
    rs=[dotrange(axis,interval(x),y) for _,x in data['points']]
    assert all(a<=b<0 for a,b in rs)
    bounds[key]={'count':len(rs),'strictSign':'negative',
                 'minimumAbsoluteDotLowerBin':pow2(min(-b for _,b in rs)),
                 'maximumAbsoluteDotUpperBin':pow2(max(-a for a,_ in rs))}
assert not p0<=ring[i]<=p1 and lo>hi
assert int(word[0],16)>>3==int(data['origin'][i][0],16)>>3
allParallel=sum(bool(any(vec(v))) and not any(cross(vec(v),normal)) for n,v,o,owners in data['planes'])
result=dict(**anchor,axis=i,pointCount=len(xs),axisWordSteps=abs(int(word,16)-int(data['origin'][i],16)),
    normalizedSavedSeparationPower2=-56,closedAxisGapPower2=pow2(lo-hi),closedAxisGapEqualsPower2=lo-hi==Q(2)**pow2(lo-hi),
    frozenRingPlaneAdmitsPointCell=False,parallelClosedCellsMeet=False,roundToNearestEvenExcludedByClosedSuperset=True,
    varyingPlaneNormal=bounds,sameFramePlanes=len(data['planes']),sameFrameParallelPlanes=allParallel,alternativePlanes=matches)
print(json.dumps(result,sort_keys=True,separators=(',',':')))
