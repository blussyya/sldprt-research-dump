from fractions import Fraction as Q
from pathlib import Path
import json
import lzma
import struct
import sys

S,E,V=map(Path,sys.argv[1:4])
sys.path.insert(0,str(E))
from box import clip,into,minus,plus,project,signed_root,square

def dec(s):return tuple(Q(q[0]) for q in struct.iter_unpack('>d',bytes.fromhex(s)))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def sg(ts):return 1 if ts[0]>0 else -1 if ts[1]<0 else 0

def pose(y,M,N,r,R,sgx,sgz):
    x=signed_root(minus((r*r,r*r),square(y)),sgx)
    z=signed_root(minus((R*R,R*R),square(plus(y,(M,M)))),sgz)
    return x,None if z is None else minus(z,(N,N))

def search(box,offsets,R,H):
    x,y,z=box
    M,N=offsets
    sgx=sg(x)
    sgz=sg(plus(z,(N,N)))
    if not sgx or not sgz:return dict(status='signed continuation guard withheld'),None
    pending=[(y,0,'')]; visited=0; E=0; K=0
    while pending and visited<1023:
        s,n,w=pending.pop()
        visited+=1
        a,b=pose(s,M,N,R,H,sgx,sgz)
        if clip(x,a) is None or clip(z,b) is None:
            E+=1
            continue
        t=sum(s)/2
        a,b=pose((t,t),M,N,R,H,sgx,sgz)
        if into(a,x) and y[0]<t<y[1] and into(b,z):
            return dict(status='strict endpoint witness',rawBranchSigns=[sgx,sgz],path=w,visited=visited,excluded=E),t
        if n>=50:
            K+=1
            continue
        pending.extend([((s[0],t),n+1,w+'0'),((t,s[1]),n+1,w+'1')])
    return dict(status='strict exclusion' if not K and not pending else 'withheld',visited=visited,excluded=E,pending=len(pending),depthWithheld=K),None

p=json.loads((V/'proof.json').read_bytes())
r,=json.load(sys.stdin)
q,=(a for a in json.load(lzma.open(S/'EXP2271/net.json.xz')) if a['h']==r['h'])
assert all(q[k]==r[k] for k in ('h','config','code','digest','streamDigest','status','group'))
assert p['h']==r['h'] and p['frame']==r['digest']
known={x['vertex']:x['strictSharedPoint'] for x in p['checkedSharedCarrierPointCells']}
res=[]
for a in r['hit']:
    assert a['reason']=='verified pair'
    curves={s[0]:[t for t in map(dec,b)] for s,b in zip(a['ordered'],a['sv'],strict=True)}
    O,A,(r0,)=curves[289]
    P,D,(r1,)=curves[288]
    E0=cross(A,D)
    frame=D,E0,A
    assert all(dot(k,k)==1 and all(y in (-1,0,1) for y in k) for k in frame)
    X0,U,V0,(circleR,)=map(dec,a['ring'])
    assert circleR==r1 and not any(cross(U,D)) and not any(cross(sub(X0,P),D))
    x0,yc,zc=[dot(sub(X0,O),z) for z in frame]
    assert min(r0,r1)>0 and r0*r0>x0*x0
    y0=signed_root((r0*r0-x0*x0,r0*r0-x0*x0),1)
    f0,=[u for u in a['fins'] if u[4] in known]
    f1,=[u for u in a['fins'] if u[4] not in known]
    assert known[f0[4]][0]==1 and x0
    cz=known[f0[4]][1]
    M,N=-yc,-zc
    e2,detail=search(project(f1[-1],O,frame),(M,N),r0,r1)
    route=None
    if detail is not None:
        ly,hy=min(detail,y0[0]),max(detail,y0[1])
        side=1 if x0>0 else -1
        if e2['rawBranchSigns']==[side,cz] and not y0[0]<=detail<=y0[1]:
            a0,b0=pose((ly,hy),M,N,r0,r1,side,cz)
            if a0 is not None and b0 is not None and sg(a0)==side and sg(plus(b0,(N,N)))==cz:
                route=dict(simpleFiniteBranch=True,distinctYEndpoints=True,sameLiteralCarrierParameters=True,
                          coordinateYMonotone=True,wholeBranchStrictRadicand=True)
    res.append(dict(edge=a['edge'],curve=a['curve'],knownCommonCircleVertex=f0[4],otherVertex=f1[4],otherPoint=e2,finiteBranch=route,
                    exactFaceAndCarrierIds=[v[:-1] for v in a['fins']]))
assert len(res)==2 and {z['edge'] for z in res}=={11,45}
print(json.dumps(dict(h=r['h'],frame=r['digest'],scope='same selected ordinary Config 0',results=sorted(res,key=lambda v:v['edge'])),
                 sort_keys=True,separators=(',',':')))
