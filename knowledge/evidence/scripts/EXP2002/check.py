from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
from math import inf,nextafter,isfinite,isqrt
from pathlib import Path
import json,struct,subprocess,sys

S=Path(sys.argv[1])
source=sys.stdin.buffer.read()
p=subprocess.check_output([sys.executable,'-B',str(S/'EXP1980/verify.py'),'original',str(S),'/dev/stdin'],input=source)
assert p==(S/'EXP1980/original-proof.json').read_bytes()
frame,=json.loads(source)
def words(h):
    b=bytes.fromhex(h); r=struct.unpack('>'+'d'*(len(b)//8),b)
    assert all(map(isfinite,r))
    return tuple(map(Q,r))
def cell(x):
    m=float(x); assert Q(m)==x
    return ((Q(nextafter(m,-inf))+x)/2,(Q(nextafter(m,inf))+x)/2)
def sub(a,b):return a[0]-b[1],a[1]-b[0]
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def sq(a):
    v=[x*x for x in a]
    return (Q(0) if a[0]<=0<=a[1] else min(v),max(v))
def norm(a):
    r=(Q(0),Q(0))
    for x in a:r=plus(r,sq(x))
    return r
def dot(a,b):
    r=(Q(0),Q(0))
    for x,y in zip(a,b):r=plus(r,mul(x,y))
    return r
def rt(a):
    q=1<<240
    def bounds(x):
        v=isqrt(x.numerator*q*q//x.denominator)
        return Q(v,q),Q(v+1,q)
    return bounds(a[0])[0],bounds(a[1])[1]
def div(a,b):
    assert b[0]>0
    return mul(a,(1/b[1],1/b[0]))
def scale(a,b):return mul(a,(b,b))
def deg(x):return (x,x)
def one(t,k):
    v=words(t['words'][k]);assert len(v)==1
    return v[0]
def mul(a,b):
    v=[x*y for x in a for y in b];return min(v),max(v)
def cross(a,b):
    return [sub(mul(a[(i+1)%3],b[(i+2)%3]),mul(a[(i+2)%3],b[(i+1)%3])) for i in range(3)]
def excludes(a):return 1 if a[0]>0 else -1 if a[1]<0 else 0
def exp(x):
    x=abs(x);p=x.numerator.bit_length()-x.denominator.bit_length()
    return p-int(x<Q(2)**p)
def interval_bin(s):
    return [None if not x else [1 if x>0 else -1,exp(x)] for x in s]

def fixed_dir_fit(positions,direction,offsets=None,witness=False):
    """Test all pairwise interval intersections for one common line with fixed direction."""
    n=len(positions)
    laws=[]
    for axis,a in enumerate(direction):
        for j,row in enumerate(positions):
            for k,other in enumerate(positions):
                # lo[j]-lambda[j]*a <= hi[k]-lambda[k]*a.
                bound=other[axis][1]-row[axis][0]
                if a==0:
                    if bound<0:return {'status':'zero-direction interval contradiction','axis':axis,'origins':[j,k]}
                elif a>0:laws.append([j,k,bound/a,axis])
                else:laws.append([k,j,bound/-a,axis])
    if offsets is not None:
        for j,k,h in offsets:laws.extend([[j,k,h,-1],[k,j,-h,-1]])
    # Each law stores lambda[k] <= lambda[j]+limit.
    X=[Q(0)]*n
    pred=[None]*n
    for i in range(n):
        last=None
        for j,k,limit,axis in laws:
            if X[k]>X[j]+limit:
                X[k]=X[j]+limit
                pred[k]=(j,k,limit,axis);last=k
        if last is None:break
    else:
        for _ in range(n):
            last=pred[last][0]
        chain=[]; end=last
        while True:
            j,k,v,ax=pred[last];chain.append([j,k,v,ax]);last=j
            if last==end:break
            assert len(chain)<=n
        assert sum(x[2] for x in chain)<0
        return {'status':'exact negative cycle','cycle':[[j,k,axis] for j,k,_,axis in chain],
                'cycleSumBound':interval_bin((sum(x[2]for x in chain),)*2)}
    origin=[]; dim=[]
    for axis,a in enumerate(direction):
        lo=max(positions[j][axis][0]-X[j]*a for j in range(n))
        hi=min(positions[j][axis][1]-X[j]*a for j in range(n))
        assert lo<=hi
        origin.append((lo+hi)/2);dim.append(lo<hi)
    values=[[o+X[j]*a for o,a in zip(origin,direction)] for j in range(n)]
    assert all(l<=v<=h for r,pos in zip(values,positions) for v,(l,h) in zip(r,pos))
    assert all(X[k]<=X[j]+lim for j,k,lim,_ in laws)
    if witness:return X,values
    return {'status':'exact common-line witness','strictOriginComponents':sum(l<v<h for r,pos in zip(values,positions) for v,(l,h) in zip(r,pos)),
            'originIntervalPositiveDimensions':sum(dim),'lawCount':len(laws)}

cones={}
side=[]
for q in frame['selected']:
    child={x['id']:x for x in q['children']}
    a,=[child[j]for j in q['supports'] if child[j]['kind']=='CONE']
    b,=[child[j]for j in q['spineSupports'] if child[j]['kind']=='CONE']
    assert a['sense']==b['sense'] and all(a['words'][k]==b['words'][k] for k in ['axis','x_axis','sin_half_angle','cos_half_angle'])
    for c in [a,b]:assert cones.setdefault(c['id'],c)==c
    side.append([q['blend'],a['id'],b['id'],q['rangeAt']])
ids=sorted(cones)
assert len(ids)==3 and len({x[1] for x in side})==1
assert len({cones[k]['words']['axis'] for k in ids})==1
D=words(cones[ids[0]]['words']['axis'])
assert sum(x*x for x in D)>0
A=tuple(map(cell,D))
points=[words(cones[j]['words']['pvec']) for j in ids]
P=[tuple(map(cell,v)) for v in points]
pairs=[]
for j,k in combinations(range(len(P)),2):
    diff=[sub(x,y)for x,y in zip(P[j],P[k])]
    region=cross(diff,A)
    signs=[excludes(x) for x in region]
    delta=[a-b for a,b in zip(points[j],points[k])]
    raw=[a[0] for a in cross([(x,x)for x in delta],[(x,x)for x in D])]
    if ids[j]==side[0][1] or ids[k]==side[0][1]:assert any(raw)
    assert all(lo<=v<=hi for v,(lo,hi) in zip(raw,region))
    pairs.append([ids[j],ids[k],bool(any(raw)),signs,[interval_bin(q)for q in region],fixed_dir_fit([P[j],P[k]],D)])
control=fixed_dir_fit([P[0],P[0],P[0]],D)
assert control['status']=='exact common-line witness'
degVec=lambda p:tuple((x,x) for x in p)
literal=fixed_dir_fit(list(map(degVec,points)),D)
assert literal['status']!='exact common-line witness'

interior=None
for k in [4,8,12,16,24,32,48,64,128]:
    q=Q(1,1<<k)
    contracted=[[(a+(b-a)*q,b-(b-a)*q)for a,b in pos]for pos in P]
    if fixed_dir_fit(contracted,D)['status']=='exact common-line witness':
        interior=k
        break
if interior is not None:
    offsets,latent=fixed_dir_fit(contracted,D,witness=True)
    assert all(a<v<b for pp,rr in zip(P,latent)for (a,b),v in zip(pp,rr))
sign_models=[]
for q in frame['selected']:
    row=next(r for r in side if r[0]==q['blend'])
    orig,derived=row[1:3]
    x,y=cones[orig],cones[derived]
    d=[sub(j,k)for j,k in zip(P[ids.index(derived)],P[ids.index(orig)])]
    h=div(dot(d,A),rt(norm(A)))
    sine=cell(one(x,'sin_half_angle'));cosine=cell(one(x,'cos_half_angle'))
    assert sine[0]>0 and cosine[0]>0
    rr=sub(cell(one(y,'radius')),cell(one(x,'radius')))
    g=rt(plus(sq(sine),sq(cosine)))
    sig=-1 if x['sense']=='-' else 1
    value=cell(words(q['rangeWords'])[0])
    tests=[]
    for fac in [1,-1]:
        v=scale(div(plus(mul(rr,cosine),scale(mul(h,sine),fac)),g),sig)
        band=sub(v,value)
        tests.append([fac,excludes(band),interval_bin(band)])
    sign_models.append([q['blend'],orig,derived,tests])

joint=[]
if interior is not None:
    anchor=side[0][1];a=cones[anchor]
    sin,cos=one(a,'sin_half_angle'),one(a,'cos_half_angle')
    sqrtA=rt(deg(sum(x*x for x in D)))
    sqrtCS=rt(deg(cos*cos+sin*sin))
    sourceCell=cell(one(a,'radius'))
    for fac in [1,-1]:
        allowed=[]; drs=[]
        for q,row in zip(frame['selected'],side,strict=True):
            _,orig,derived,_=row
            rho=words(q['rangeWords'])[0]
            sr=-1 if cones[orig]['sense']=='-' else 1
            d=offsets[ids.index(derived)]-offsets[ids.index(orig)]
            h=scale(sqrtA,d)
            dr=div(sub(scale(sqrtCS,sr*rho),scale(h,fac*sin)),deg(cos))
            a0,b0=cell(one(cones[derived],'radius'))
            allowed.append((a0-dr[0],b0-dr[1]));drs.append(dr)
        lo=max(sourceCell[0],*(x[0] for x in allowed))
        hi=min(sourceCell[1],*(x[1] for x in allowed))
        successful=lo<hi
        if successful:
            r0=(lo+hi)/2
            assert sourceCell[0]<r0<sourceCell[1] and r0>0
            for row,dr in zip(side,drs):
                a0,b0=cell(one(cones[row[2]],'radius'))
                assert a0<r0+dr[0]<=r0+dr[1]<b0
        joint.append([fac,'exact in-cell witness on fixed constructed line' if successful else 'no strict radius witness for this line and fixed angle/range words',
                      interval_bin((hi-lo,hi-lo))])
out={'file':frame['h'],'config':frame['config'],'stream':frame['stream'],'frame':frame['frame'],'expandedDigest':frame['expandedDigest'],
    'orderedBlendSides':side,'coneOrder':ids,'allClosedCellCrossTests':pairs,
    'commonSavedAxis':fixed_dir_fit(P,D),'strictInteriorContractionExponent':interior,'allLatentWordMeridianModels':sign_models,'meridianRadiusTestOnConstructedLine':joint,'literalJointControl':literal,'identicalBoxControl':control,'previousSemanticProofSHA256':sha256(p).hexdigest()}
print(json.dumps(out,separators=(',',':'),sort_keys=True))
