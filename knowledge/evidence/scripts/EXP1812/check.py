from fractions import Fraction as Q
from functools import cache
import json,lzma,sys

def basis(knots,p,n,t,k):
    @cache
    def w(i,j):
        if not i<=k<=i+j:
            return Q(0)
        if not j:
            return Q(i==k)
        a,b=knots[i+j]-knots[i],knots[i+j+1]-knots[i+1]
        return ((t-knots[i])*w(i,j-1)/a if a else 0)+((knots[i+j+1]-t)*w(i+1,j-1)/b if b else 0)
    return tuple(w(i,p) for i in range(n))

def eval_basis(points,weights):
    return tuple(sum(a*x for a,x in zip(weights,col) if a) for col in zip(*points))

def cell(knots,p,n,t):
    return next(k for k in range(p,n) if knots[k]<=t<knots[k+1] or
                (t==knots[n]==knots[k+1] and knots[k]<t))

def de_boor(points,knots,p,t,k):
    a=list(points[k-p:k+1])
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            i=k-p+j
            t0,t1=knots[i],knots[i+p-r+1]
            u=(t-t0)/(t1-t0)
            a[j]=tuple((1-u)*x+u*y for x,y in zip(a[j-1],a[j]))
    return a[p]

def derive(points,k,p):
    out=[]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        den=k[i+p+1]-k[i+1]
        out.append(tuple((y-x)*p/den if den else Q(0) for x,y in zip(a,b)))
    return out,k[1:-1],p-1

def side(points,k,p,t):
    j=cell(k,p,len(points),t)
    a=eval_basis(points,basis(k,p,len(points),t,j))
    assert a==de_boor(points,k,p,t,j)
    return a

def exponent(q):
    assert q>0
    i=0
    while q<4**i if i>=0 else q<Q(1,4**(-i)):
        i-=1
    while q>= (Q(4**(i+1)) if i+1>=0 else Q(1,4**(-i-1))):
        i+=1
    return i
frames=json.load(sys.stdin)
[f]=frames
[s]=f['associations']
audit=s.pop('periodicAudit')
baseline=json.loads(lzma.open(sys.argv[1]).readline())
assert f==next(z for z in baseline if (z['h'],z['stream'],z['frame'])==(f['h'],f['stream'],f['frame']))
select=next(z for z in json.loads(lzma.open(sys.argv[2]).read())['rows'] if z['h']==f['h'])
assert select['code']==f['code'] and select['sel']['selected']==f['config']==0
assert select['primaryFaces']==0 and select['localKeptFaces']==select['native']['faces']==8
a,b=s['axes']
nu,nv=a['nc'],b['nc']
p,r=a['p'],b['p']
U,V=[list(map(Q,t)) for t in audit['knots']]
assert not s['rat'] and s['dim']==3 and a['periodic'] and not b['periodic']
raw=list(map(Q,audit['controls']))
grid=[[tuple(raw[3*(i*nv+j):3*(i*nv+j+1)])+(Q(1),) for i in range(nu)] for j in range(nv)]
ub,vb=[U[p],U[nu]],[V[r],V[nv]]
extra={}
for name,ends in [('canonical',ub),('stored-original',list(map(Q,audit['interval']['original_uint']))),('stored-extended',list(map(Q,audit['interval']['extended_uint'])))]:
    if not (ub[0]<=ends[0]<ends[1]<=ub[1]):
        extra[name]={'outsideCanonical':True}
        continue
    profiles=[tuple(side(pts,U,p,x) for pts in grid) for x in ends]
    dprofiles=[tuple(side(*derive(pts,U,p)[:2],p-1,x) for pts in grid) for x in ends]
    witnesses=[]
    sampled=0
    for j in range(r,nv):
        lo,hi=V[j:j+2]
        if lo==hi: continue
        dist=[]
        for i in range(r+1):
            x=lo+(hi-lo)*Q(i+1,r+2)
            vals=[side(z,V,r,x) for z in profiles]
            dif=[side(z,V,r,x) for z in dprofiles]
            assert vals[0][-1]==vals[1][-1]==1 and dif[0][-1]==dif[1][-1]==0
            dist.append([sum((k-l)**2 for k,l in zip(*z)) for z in [vals,dif]])
            sampled+=1
        witnesses.append([j,[next(([i,exponent(z[k])] for i,z in enumerate(dist) if z[k]),None) for k in range(2)]])
    extra[name]={'equalControlProfiles':profiles[0]==profiles[1],'equalDerivativeProfiles':dprofiles[0]==dprofiles[1],
                 'tested':sampled,'cells':len(witnesses),'positionMismatchCells':sum(x[1][0] is not None for x in witnesses),
                 'uDerivativeMismatchCells':sum(x[1][1] is not None for x in witnesses),
                 'firstPositionMismatch':next((x for x in witnesses if x[1][0]),None),
                 'firstDerivativeMismatch':next((x for x in witnesses if x[1][1]),None)}
print(json.dumps({'h':f['h'],'code':f['code'],'stream':f['stream'],'frame':f['frame'],'config':f['config'],'expandedDigest':f['expandedDigest'],
'ids':[s[k] for k in ('surface','nurbs','data','face')],'canonical':[[str(x) for x in z] for z in (ub,vb)],
'knotExtents':[[str(k[0]),str(k[-1])] for k in (U,V)],'intervalRelation':{k:[Q(x)==y for x,y in zip(v,ub if k.endswith('uint') else vb)] for k,v in audit['interval'].items()},
'selectedLocalScope':{'config':0,'primaryFaces':0,'localKeptFaces':8},'closedU':audit['closedU'],'loops':audit['loops'],'shells':audit['shells'],'profiles':extra},separators=(',',':')))
