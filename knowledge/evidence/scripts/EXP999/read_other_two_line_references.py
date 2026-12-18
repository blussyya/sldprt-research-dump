"""Read the temporary-axis and sketch-line forms of the checked plane."""
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/'EXP183'),str(B/'EXP170')]
from arrays import inputs
from names import candidates,features_tag

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def unit(v):
    return tuple(x/math.hypot(*v)for x in v)

def vec(b,a):
    return struct.unpack_from('<3d',b,a)

root,maps,checked=map(Path,sys.argv[1:4])
raw_geo='--geometry' in sys.argv[4:]
W=defaultdict(list)
for r in json.loads(checked.read_text())['rows']:
    if r['kind']!='named axes':
        W[r['file']].append(r)

OUT=[]
C=Counter()
mark=bytes.fromhex('c7cfffffc7cfffff')
for f in inputs(root,maps):
    for r in W.pop(f['sha'],()):
        b=f['streams'][r['stream']]['data']
        p,z=r['at'],r['nextAt']
        kind=r['kind']
        t=p+257+72*r['rotation']
        marks=[m.start()+t for m in re.finditer(re.escape(mark),b[t:z])]
        assert len(marks)==2
        earlier={i:(a,n) for a,_,i,n in candidates(b,features_tag(b)) if a<p}
        origin,n=vec(b,p+45),vec(b,p+69)
        links=[]
        for j,a in enumerate(marks):
            ref=a-(110 if kind=='temporary axis' else 48)
            source,stamp=struct.unpack_from('<II',b,ref)
            source_at,source_name=earlier[source]
            release=struct.unpack_from('<I',b,a+12)[0]
            position,direction=vec(b,a+40),vec(b,a+64)
            error=abs(math.hypot(*direction)-1)
            assert error<=1e-12
            off=abs(dot(n,sub(position,origin)))
            local=struct.unpack_from('<I',b,ref+8)[0] if kind=='temporary axis' else None
            shifted={d:abs(math.hypot(*vec(b,a+64+d))-1)<=1e-12 for d in (-8,-2,2,8)}
            x=dict(referenceAt=ref,source=source,sourceAt=source_at,stamp=stamp,sourceNameLength=len(source_name),
                   release=release,markersAt=a,pointAt=a+40,directionAt=a+64,lengthError=error,
                   planeOffsetErrorMetres=off,axisLocalWord=local,
                   normalDotError=abs(dot(n,direction)),shiftedControls=shifted)
            if raw_geo:
                x.update(point=position,direction=direction)
            links.append((x,position,direction))
        A,B=links
        parallel=math.hypot(*cross(A[2],B[2]))<=1e-12
        q=unit(cross(A[2],sub(B[1],A[1])) if parallel else cross(A[2],B[2]))
        o=tuple(dot(A[1],q)*v for v in q)
        entry=dict(file=r['file'],stream=r['stream'],code=r['code'],plane=r['parent'],at=p,nextAt=z,kind=kind,
                   parallel=parallel,normalError=math.dist(n,q),reversedNormalError=math.dist(n,tuple(-v for v in q)),
                   originErrorMetres=math.dist(o,origin),refs=[A[0],B[0]])
        if raw_geo:
            entry.update(normal=n,origin=origin)
        OUT.append(entry)
        C[kind]+=1
assert not W
print(json.dumps(dict(counts=C,rows=OUT),indent=1))
