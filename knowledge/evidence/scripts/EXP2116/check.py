"""Test literal sample positions without interpreting companion parameters."""
from collections import Counter
from fractions import Fraction as F
import json
import lzma
import math
import struct
import sys

def values(raw):
    b=bytes.fromhex(raw[2]); assert len(b)==raw[1]-raw[0] and len(b)%8==0
    for i in range(0,len(b),8):
        a,=struct.unpack_from('>d',b,i)
        yield a,F(a) if math.isfinite(a) and a!=-3.14158e13 else None,bool(b[i]&128)

def qs(raw):return tuple(q for _,q,_ in values(raw))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def cell(v, q, negative):
    lo=(F(math.nextafter(v,-math.inf))+q)/2
    hi=(F(math.nextafter(v,math.inf))+q)/2
    return ((lo,F(0)) if negative else (F(0),hi)) if v==0 else (lo,hi)

def sq(a,b):return 0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b)
def dot_box(r, a):
    pairs=[(k*x,k*y) for k,(x,y) in zip(a,r,strict=True)]
    return sum(min(x,y) for x,y in pairs),sum(max(x,y) for x,y in pairs)
def add_box(a):
    return sum(x for x,y in a),sum(y for x,y in a)
def off_origin(box,o):return tuple((x-t,y-t) for (x,y),t in zip(box,o,strict=True))
def scale_box(t,a):
    lo,hi=map(lambda x:x*t,a)
    return min(lo,hi),max(lo,hi)
def mul_box(a,b):
    corners=[x*y for x in a for y in b]
    return min(corners),max(corners)

def cylinder(xyz,box,o,n,r):
    q=sub(xyz,o);n2=dot(n,n);t=r*r*n2
    cross=(q[1]*n[2]-q[2]*n[1],q[2]*n[0]-q[0]*n[2],q[0]*n[1]-q[1]*n[0])
    true=dot(cross,cross)-t
    assert true==dot(q,q)*n2-dot(q,n)**2-t
    rel=off_origin(box,o)
    a=((0,n[2],-n[1]),(-n[2],0,n[0]),(n[1],-n[0],0))
    lo,hi=add_box([sq(*dot_box(rel,k)) for k in a])
    return true==0, t<lo or hi<t

def tor_sign(rho2,z2,R,r):
    a=rho2+z2+R*R-r*r
    assert a>0 and rho2>=0 and z2>=0
    q=a*a-4*R*R*rho2
    return int(q>0)-int(q<0)

def ring_test(r2,z2,R,r):
    rr=min(max(R*R,r2[0]),r2[1])
    # The radial residual decreases up to R and increases afterwards.
    low=tor_sign(rr,z2[0],R,r)
    highs=[tor_sign(d,z2[1],R,r) for d in r2]
    return low>0 or max(highs)<0

def strictly_contains_root(lo,hi,s):
    if s==0:return lo<0<hi
    if s<0:return False
    return (hi>0 and max(lo,0)**2<s<hi**2) or (lo<0 and max(-hi,0)**2<s<lo**2)

def root_bounds(q,p=256):
    assert q>=0
    d=1<<p
    v=math.isqrt(q.numerator*d*d//q.denominator)
    lo=F(v,d); hi=lo if lo*lo==q else F(v+1,d)
    assert lo*lo<=q<=hi*hi
    return lo,hi

def tilted_branch(box,Q,B,r,axis,sgn,mode='axis-line',bits=256):
    n2=dot(B,B); j=[k for k in range(3) if k!=axis];a,b=j
    assert B[axis]==0
    rel=off_origin(box,Q)
    cross2=sq(*dot_box(((0,0) if k==axis else rel[k] for k in range(3)),
                      tuple(B[b] if k==a else -B[a] if k==b else 0 for k in range(3))))
    if mode=='axis-line':
        lo=r*r-cross2[1]/n2;hi=r*r-cross2[0]/n2
    else:
        assert mode=='raw-affine'
        lo=r*r*n2*n2-cross2[1];hi=r*r*n2*n2-cross2[0]
    if hi<0:return None
    z=(root_bounds(max(0,lo),bits)[0],root_bounds(hi,bits)[1])
    return tuple(t+Q[axis] for t in scale_box(sgn,z)),lo

def coupled_witness(box,P,A,R,r,Q,B,X,cyl,k):
    [x]=[j for j in range(3) if j!=k and B[j]==0]
    [y]=[j for j in range(3) if j not in (x,k)]
    rx=box[x]
    def rs(a,b,lo,hi):
        z=list(box);z[y]=a,b;z[k]=lo,hi
        return list(z)
    def tor_interval(ranges):
        t=off_origin(ranges,P)
        r2=add_box([sq(*t[j]) for j in (x,y)])
        z2=sq(*t[k])
        ls=tor_sign(min(max(R*R,r2[0]),r2[1]),z2[0],R,r)
        us=max(tor_sign(a,z2[1],R,r) for a in r2)
        if ls>0:return 1
        if us<0:return -1
        return 0
    def sample(j,n):
        lo,hi=box[j]
        return lo+(hi-lo)*F(n,32)
    hit={}
    for sg in (-1,1):
      for iy in range(1,32,2):
       for iz in range(1,32,2):
        a,b=sample(y,iy),sample(k,iz)
        scope=rs(a,a,b,b)
        sol=tilted_branch(scope,Q,B,cyl,x,sg)
        if sol is None:continue
        zz,val=sol
        if val<=0 or not rx[0]<zz[0]<=zz[1]<rx[1]:continue
        scope[x]=zz
        h=tor_interval(scope)
        if h:hit.setdefault((sg,h),[]).append((iy,iz,a,b))
    for sg in (-1,1):
      for i,j,a,b in hit.get((sg,-1),[]):
       for m,n,c,d in hit.get((sg,1),[]):
        region=rs(min(a,c),max(a,c),min(b,d),max(b,d))
        sol=tilted_branch(region,Q,B,cyl,x,sg)
        if sol is None:continue
        zz,val=sol
        if val>0 and rx[0]<zz[0]<=zz[1]<rx[1]:
            n2=dot(B,B)
            assert X[x]==0 and dot(X,X)==n2 and dot(X,B)==0
            assert tuple(0 if z==x else B[k] if z==y else -B[y] for z in range(3)) in [X,tuple(-v for v in X)]
            repeated=[]
            for mode in ('axis-line','raw-affine'):
                for bits in (256,384):
                    finite,lower=tilted_branch(region,Q,B,cyl,x,sg,mode,bits)
                    vanish,other=tilted_branch(region,Q,B,cyl,x,-sg,mode,bits)
                    assert lower>0 and other>0 and rx[0]<finite[0]<=finite[1]<rx[1]
                    assert vanish[1]<rx[0] or rx[1]<vanish[0]
                    checks=[]
                    for sign,v,w in ((-1,a,b),(1,c,d)):
                        r0=rs(v,v,w,w)
                        r0[x],lower=tilted_branch(r0,Q,B,cyl,x,sg,mode,bits)
                        assert lower>0 and tor_interval(r0)==sign
                        checks.append(sign)
                    repeated.append([mode,bits,checks])
            return {'status':'strictJointExistence','rootSign':sg,'fixedRootAxis':x,
                    'negativePointWeights':[i,j,32], 'positivePointWeights':[m,n,32],
                    'sameSignBracketReplays':repeated}
    return {'status':'inconclusive','strictInteriorSigns':[[sg,h,len(v)] for (sg,h),v in sorted(hit.items())]}

old=json.loads(lzma.open(sys.argv[1]).read())
want={}
for h,i,f,d,rs in old['scope']:
    for a,b,u,k,n,p,c,m in rs:
        if u==4 and sorted(k)==['CYLINDER','TORUS']:
            want.setdefault((h,i,f),{}).setdefault(n,[]).append((a,b,k,p,c,m,d))
source=json.load(sys.stdin)
seen=set();C=Counter(); controls=[]
for frame in source:
    key=frame['h'],frame['stream'],frame['frame']
    matching=want[key]
    for r in frame['rings']:
        if r['curve'] not in matching:
            C['notInResidualCohort']+=1;continue
        target=matching[r['curve']]
        C['records']+=1
        seen.add((key,r['curve']))
        P=qs(r['tor']['origin']);A=qs(r['tor']['axis'])
        Q=qs(r['cyl']['origin']);B=qs(r['cyl']['axis'])
        R,=qs(r['tor']['major']);rad,=qs(r['tor']['minor']);cyl,=qs(r['cyl']['radius'])
        assert R>rad>0 and cyl>0 and sum(x*x for x in A)==1
        [k]=[i for i,a in enumerate(A) if a]
        K=[j for j in range(3) if j!=k]
        aligned=(B==A or B==tuple(-a for a in A))
        coaxial=aligned and all(P[j]==Q[j] for j in K)
        C['aligned']+=aligned;C['coaxial']+=coaxial
        X=list(values(r['xyz']));U=qs(r['uv']);n=r['n']
        uv0=r['uv'][0]
        assert all(z-a<=32*(n+1) and uv0<=a<z<=r['uv'][1] and t==r['order'] and c==r['companion'] and ch==r['chart'] and l==n and d==frame['expandedDigest']
                   for a,z,t,c,ch,l,d in target)
        remainder=sum(z-a for a,z,*_ in target);C['coarseBytes']+=remainder
        ts=[r['uv'][0]+32*j for j in range(n)]
        extra=sum(max(0,z-max(a,uv0+32*n)) for a,z,*_ in target)
        C['extraCoarseBytes']+=extra
        counts=Counter(); details=[]
        alternatives=[]
        idxC=r['order'].index('CYLINDER')
        for j,at in enumerate(ts):
            cols=[s for s in range(4) if any(a<=at+8*s and at+8*s+8<=z for a,z,*_ in target)]
            if not cols: C['rowsNotCoarse']+=1;continue
            C['rows']+=1
            counts['rows']+=1
            p=tuple(v[1] for v in X[3*j:3*j+3]); assert all(v is not None for v in p)
            b=tuple(cell(*v) for v in X[3*j:3*j+3])
            ph=sub(p,P)
            tv=tor_sign(sum(ph[i]**2 for i in K),ph[k]**2,R,rad)==0
            cv,cr=cylinder(p,b,Q,B,cyl)
            B0=off_origin(b,P); r2=add_box([sq(*B0[i]) for i in K]);z2=sq(*B0[k])
            tr=ring_test(r2,z2,R,rad)
            box_joint_non=tr or cr
            restricted=False; common=False
            D=sub(Q,P);d2=sum(D[i]**2 for i in K)
            cb=off_origin(b,Q)
            n2=dot(B,B)
            dotD=dot_box(cb,tuple(2*D[i] if i in K else 0 for i in range(3)))
            transverse=tuple(B[i] if i in K else F(0) for i in range(3))
            pitch=dot_box(cb,transverse)
            # Cancel the large shared axial square before enclosing the exact tilt.
            tilt=scale_box(1/n2,add_box([
                scale_box(-dot(transverse,transverse),sq(*cb[k])),
                scale_box(2*B[k],mul_box(cb[k],pitch)),sq(*pitch)]))
            lo,hi=add_box([dotD,tilt])
            new=(max(r2[0],cyl*cyl+d2+lo),min(r2[1],cyl*cyl+d2+hi))
            restricted=new[1]<new[0] or ring_test(new,z2,R,rad)
            if coaxial:
                ss=rad*rad-(cyl-R)**2
                if r2[0]<cyl*cyl<r2[1] and strictly_contains_root(*B0[k],ss):
                    assert not box_joint_non and not restricted
                    common=True
            for t,v in [('literalTORUS',tv),('literalCYLINDER',cv),('literalBoth',tv and cv),
                        ('boxTORUSMiss',tr),('boxCYLINDERMiss',cr),('ordinaryReject',box_joint_non),
                        ('jointRestrictedReject',restricted),('additionalJointReject',restricted and not box_joint_non),
                        ('strictCommonCoaxialBox',common)]:
                C[t]+=v;counts[t]+=v
            if not (box_joint_non or restricted) and not common:
                witness=coupled_witness(b,P,A,R,rad,Q,B,qs(r['cyl']['x']),cyl,k)
                C[witness['status']]+=1
                limit=r['limits'][0]
                assert j==0 and limit and limit['kind']=='L' and qs(limit['h'])==p
                witness['startLExactCenterCopy']=limit['index']
                actual=[]
                if r['fins'] is not None:
                    n2=dot(B,B);X0=qs(r['cyl']['x'])
                    for z in r['fins']['rows']:
                        w=qs(z['xyz']);v=sub(w,Q)
                        radial=dot(v,v)*n2-dot(v,B)**2-cyl*cyl*n2
                        other=sub(w,P)
                        tor=tor_sign(sum(other[t]**2 for t in K),other[k]**2,R,rad)
                        aff=dot(v,X0)**2+v[witness['fixedRootAxis']]**2-cyl*cyl*n2*n2
                        actual.append([z['id'],z['point'],z['surface'],w==p,radial==0,aff==0,tor==0])
                assert len(actual)==2
                assert sorted(a[2] for a in actual)==sorted([r['tor']['id'],r['cyl']['id']])
                assert sum(a[3] for a in actual)==1 and not any(any(a[4:]) for a in actual)
                witness['actualFinRead']=actual
            else:
                witness=None
            if tv or cv or common or not box_joint_non:details.append([j,cols,tv,cv,common,restricted,witness])
            if aligned and 2*idxC+1 in cols:
                v=U[4*j+2*idxC+1]
                if v is not None:
                    axial=dot(sub(p,Q),B); good=axial==v
                    C['coarseAxialExact']+=good
                    if good:alternatives.append([j,at+8*(2*idxC+1),tv,cv,v==0])
        controls.append([key,r['curve'],r['chart'],r['companion'],r['order'],n,remainder,extra,
                         aligned,coaxial,counts,details,alternatives])
assert seen=={(key,n) for key,rs in want.items() for n in rs}
assert C['coarseBytes']==2080
print(json.dumps(dict(count=C,scope=controls),sort_keys=True,separators=(',',':')))
