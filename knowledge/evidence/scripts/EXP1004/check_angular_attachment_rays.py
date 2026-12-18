"""Compare typed angle parameters with their saved display rays."""
from collections import Counter,defaultdict
import gzip
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

root,maps,source=map(Path,sys.argv[1:])
W=defaultdict(list)
for r in json.loads(gzip.decompress(source.read_bytes())):
    if r[-1]:
        W[r[0],r[1]].append(r)

def vec(b,a):
    return struct.unpack_from('<3d',b,a)

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def unit(v):
    return tuple(x/math.hypot(*v)for x in v)

def angle(a,b):
    return math.atan2(math.hypot(*cross(a,b)),dot(a,b))

def perturb(a,b):
    # Rotate the second unit ray toward the first, or out of a collinear pair.
    u,v=unit(a),unit(b)
    e=sub(u,tuple(dot(u,v)*t for t in v))
    if math.hypot(*e)<=1e-12:
        option=min(zip(v,((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))),key=lambda q:abs(q[0]))[1]
        e=cross(v,option)
    n=unit(e)
    delta=1e-4
    return tuple(a*math.cos(delta)+b*math.sin(delta)for a,b in zip(v,n))

T=1e-9
counts=Counter()
rows=[]
for f in inputs(root,maps):
    for s in f['streams']:
        h,i,b=f['sha'],s['id'],s['data']
        for r in W.pop((h,i),()):
            q=r[-1][0][-1]
            value=r[11]
            a0=struct.unpack_from('<d',b,value)[0]
            assert b[value:value+8]==b[q+298:q+306]
            A,B,C,D=[vec(b,q+t)for t in (56,80,104,128)]
            first,second=sub(A,B),sub(C,D)
            assert min(math.hypot(*first),math.hypot(*second))>T
            ray=angle(first,second)
            ref=2*math.pi-ray
            adjusted=angle(first,perturb(first,second))
            mismatch=abs(a0-ray)>T and abs(a0-ref)>T
            projection_ratio=math.tan(ray)/math.tan(a0) if mismatch and abs(math.tan(a0))>1e-12 else None
            p=dict(file=h,stream=i,code=f['version'],at=q,typedValueAt=value,typedAngleRadians=a0,
                   angleBetweenRaysRadians=ray,commonOriginMetres=math.dist(B,D),direct=abs(a0-ray)<=T,
                   supplement=abs(a0-(math.pi-ray))<=T,reflex=abs(a0-ref)<=T,
                   fullTurnWithCoincidentRays=ray<=T and abs(a0-2*math.pi)<=T,
                   rotationControl=any(abs(v-a0)<=T for v in (adjusted,2*math.pi-adjusted)),
                   zeroFirstValue=struct.unpack_from('<d',b,q+40)[0]==0,
                   minusOne=struct.unpack_from('<d',b,q+48)[0]==-1,
                   slopeRatioWhenDifferent=projection_ratio)
            rows.append(p)
            counts['checked']+=1
            for k,v in p.items():
                if isinstance(v,bool):
                    counts[k]+=v
            counts['commonRayOrigin']+=p['commonOriginMetres']<=T
            counts['otherwiseUnknownAngle']+=mismatch
assert not W
print(json.dumps(dict(counts=counts,rows=rows),indent=1))
