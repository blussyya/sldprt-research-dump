from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

s=Path(sys.argv[1])/'EXP2156/check.py'
exec(compile(s.read_text().split('counts=Counter()',1)[0],str(s),'exec'),globals())

def between(a,b):return not any(cross(a,b))

def frame(N,X):
    Y=cross(N,X);z=dot(X,cross(Y,N))
    if not z:return None
    return tuple(mul(k,1/z)for k in (cross(Y,N),cross(N,X),cross(X,Y)))

def evaluate(S,M,N,u,v0,us,vs,rawTarget=False):
    role=S['type']
    if role not in ('PLANE','CYLINDER','CONE','SPHERE','TORUS'):return 'unsupportedCarrier'
    O=v(S,'pvec' if role in ('PLANE','CYLINDER','CONE') else 'centre')
    H=v(S,'normal' if role=='PLANE' else 'axis')
    if sq(H)==0:return 'zeroSupportAxis'
    d=sub(M,O)
    if rawTarget:
        W=frame(H,v(S,'x_axis'))
        if W is None:return 'singularRawCarrier'
    if role=='PLANE':
        K=W[2] if rawTarget else H
        return 'exactRing' if not(dot(d,K) or dot(u,K) or dot(v0,K)) else 'strictWholeLocusMismatch'
    if role=='TORUS':
        R,=v(S,'major_radius');r,=v(S,'minor_radius')
        if rawTarget:
            local=lambda D:[dot(D,j)for j in W]
            M,u,v0=local(d),local(u),local(v0)
            H=(F(0),F(0),F(1))
            O=(F(0),F(0),F(0))
            d=M
        if not R>0 or not r>0:return 'positiveTorusRadiiGuard'
        aa=sq(H)
        r2a=sq(u)*us;r2b=sq(v0)*vs
        if r2a==r2b and not dot(u,v0):
            # On a geometric circle the squared norm is affine in cos and sin.
            D=sq(d)+r2a; m=dot(d,H)
            a,b=dot(d,u),dot(d,v0)
            h,k=dot(H,u),dot(H,v0)
            L=D+R*R-r*r
            C=L*L-4*R*R*(D-m*m/aa)
            lin=lambda x,y:4*(D-R*R-r*r)*x+8*R*R*m*y/aa
            X=4*(a*a+R*R*h*h/aa)*us
            Y=4*(b*b+R*R*k*k/aa)*vs
            if lin(a,h) or lin(b,k) or a*b+R*R*h*k/aa or X!=Y or C+X:
                return 'strictWholeLocusMismatch'
            return 'exactRing' if L>=0 and L*L>=4*(a*a*us+b*b*vs) else 'torusBranchGuard'
        if us!=1 or vs!=1:return 'supportedBasisGuard'
        def polynomial(P):
            q=sub(P,O);D=sq(q);h=dot(q,H)
            L=D+R*R-r*r
            return L*L-4*R*R*(D-h*h/aa)
        def point(t):
            return add(M,mul(add(mul(u,1-t*t),mul(v0,2*t)),F(1,1+t*t)))
        if any(polynomial(point(q)) for q in range(-4,5)):return 'strictWholeLocusMismatch'
        return 'exactRing' if R>r else 'torusBranchGuard'
    if role=='SPHERE':
        R,=v(S,'radius')
        e=(lambda a,b:sum(dot(a,k)*dot(b,k)for k in W)) if rawTarget else (lambda a,b:dot(a,b))
        base=e(d,d)-R*R
        linear=lambda a:2*e(d,a)
        branch=True
    else:
        R,=v(S,'radius')
        if R<0:return 'negativeSupportRadius'
        if rawTarget:
            X=v(S,'x_axis');rows=frame(H,X)
            if rows is None:return 'singularRawCarrier'
            e=lambda a,b:sum(dot(a,k)*dot(b,k)for k in rows[:2])
            projection=lambda a: dot(a,rows[2])
        else:
            e=lambda a,b:dot(a,b)-dot(a,H)*dot(b,H)/sq(H)
            projection=lambda a:dot(a,H)
        if role=='CYLINDER':
            if R<=0:return 'nonpositiveCylinderRadius'
            base=e(d,d)-R*R
            linear=lambda a:2*e(d,a)
            branch=True
        else:
            if not rawTarget and sq(H)!=1:return 'geometricConeAxisGuard'
            c,=v(S,'cos_half_angle');s,=v(S,'sin_half_angle')
            if c<=0:return 'coneAngleGuard'
            h0=c*R+s*projection(d)
            a0,b0=s*projection(u),s*projection(v0)
            branch=h0>0 and h0*h0>a0*a0*us+b0*b0*vs
            rad=e
            base=c*c*rad(d,d)-h0*h0
            linear=lambda a:2*(c*c*rad(d,a)-h0*s*projection(a))
            e=lambda a,b:c*c*rad(a,b)-s*s*projection(a)*projection(b)
    A=e(u,u)*us;B=e(v0,v0)*vs
    if base+A or A!=B or e(u,v0) or linear(u) or linear(v0):
        return 'strictWholeLocusMismatch'
    return 'exactRing' if branch else 'positiveConeBranchUnproved'

old=json.load(lzma.open(sys.argv[2]))
select={tuple((z['h'],r['edge']))for z in old['sources']for r in z['results']if r['status']=='exactCircleFrameGuard'}
assert len(select)==139
focus={z['h'] for z in old['sources']
       if z['counts'].get('fullBodyCircleRoster') and not z['counts'].get('fullRingRosterStrictRefusal')}
assert len(focus)==13
out=[];count=Counter();by=defaultdict(Counter);bySource=defaultdict(Counter)
for z in json.load(sys.stdin):
 for r in z['rims']:
    key=(z['h'],r['edge'])
    if key not in select:continue
    select.remove(key)
    a=r['source'];M,N,X=[v(a,k)for k in ('centre','normal','x_axis')];R,=v(a,'radius')
    assert not ortho(N,X) and R>0 and sq(N)>0
    basis=([F(1),F(0),F(0)],[F(0),F(1),F(0)],[F(0),F(0),F(1)])
    U=next(cross(N,x)for x in basis if any(cross(N,x)));V=cross(N,U)
    assert not (dot(N,U) or dot(N,V) or dot(U,V)) and sq(U)>0 and sq(V)>0
    a0,b0=R*R/sq(U),R*R/sq(V)
    p,q=mul(X,R),mul(cross(N,X),R)
    rawok=bool(sq(p) and sq(q))
    res=[];rec=Counter()
    for u in r['uses']:
        S=u['surface']
        g=evaluate(S,M,N,U,V,a0,b0)
        r1=evaluate(S,M,N,p,q,F(1),F(1)) if rawok else 'singularRawCircle'
        r2=evaluate(S,M,N,p,q,F(1),F(1),True) if rawok else 'singularRawCircle'
        if S['type']!='PLANE' and ortho(v(S,'axis'),v(S,'x_axis')):
            assert r1==r2
        for a,b in (('geoCircle_geoSupport',g),('rawCircle_geoSupport',r1),('rawCircle_rawSupport',r2)):
            rec[a+'_'+b]+=1;by[S['type']][a+'_'+b]+=1
        res.append(dict(face=u['face'],owner=u['owner'],surface=S['id'],kind=S['type'],
                        geometricCircleGeometricSupport=g,rawCircleGeometricSupport=r1,rawCircleRawSupport=r2))
    count.update(rec);bySource[z['h']].update(rec)
    out.append(dict(source=z['h'],edge=r['edge'],circle=r['circle'],frame=z['expanded'],stream=z['stream'],
                    code=z['code'],storedReferenceOrthogonal=dot(N,X)==0,results=res))
assert not select and len(out)==139
kinds=('geoCircle_geoSupport','rawCircle_geoSupport','rawCircle_rawSupport')
extra={}
for mode in kinds:
    extra[mode]=dict(noNewStrict=sorted(h for h in focus if not bySource[h][mode+'_strictWholeLocusMismatch']),
                     strict=sorted(h for h in focus if bySource[h][mode+'_strictWholeLocusMismatch']))
print(json.dumps(dict(counts=count,supportTypes=by,focus=extra,results=out),sort_keys=True,separators=(',',':')))
