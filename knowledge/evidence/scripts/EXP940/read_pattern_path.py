"""EXP-940. Read sketch 909's curve-pattern path in its saved reference plane."""
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
for n in (170,183,191,192,193,199,214,225,474):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from names import candidates,features_tag,inputs
from arrays import arrays,u16,u32
from virtual import recover
from placements import planes
from profile_wire_prefix import CURVE,PROFILE
from source_refs import body_width

root,maps=map(Path,sys.argv[1:])
f=next(q for q in inputs(root,maps) if q['sha'].startswith('0739c559'))
code=f['version'];assert code==8000
S=f['streams'][7];b=S['data'];assert S['type']=='Config-N-ResolvedFeatures'
F=list(candidates(b,features_tag(b)))
i,=[i for i,q in enumerate(F) if q[2]==914]
c=b.index(CURVE+PROFILE,F[i][0],F[i+1][0])
ref=c+len(CURVE+PROFILE)+2+body_width(code)
sketch=u32(b,ref);assert sketch==909
j,=[i for i,q in enumerate(F) if q[2]==sketch]
a,z=F[j][0],F[j+1][0]
placement=896086;assert a<placement<z
p=placement-body_width(code);assert u32(b,p)==2
plane_id,stamp,zero,kind,flag=struct.unpack_from('<IIHIB',b,placement)
assert (zero,kind,flag)==(0,0,1)
LW=next(s for s in f['streams'] if s['name']==S['name'].replace('ResolvedFeatures','LWDATA'))
origin,normal,M,inv=planes(LW,code)[plane_id]
R=struct.unpack_from('<9d',b,placement+15)
T=struct.unpack_from('<3d',b,placement+87)
assert R==M and T==inv and math.dist(origin,tuple(-sum(R[i*3+j]*T[j] for j in range(3)) for i in range(3)))<1e-12
raw=list(arrays(b,code));more,_=recover(b,code,raw)
q,=[r for r in raw+[v[0] for v in more] if a<r[0]<z]
def local(x):
    xy=struct.unpack_from('<2d',b,x[3]+2)
    return [origin[i]+sum(R[i*3+j]*xy[j] for j in range(2)) for i in range(3)]
pts=list(map(local,q[2]))
direction=struct.unpack_from('<3d',b,969796)
step,=struct.unpack_from('<d',b,969693)
def sub(x,y):
    return tuple(a-b for a,b in zip(x,y))
def unit(x):
    t=math.hypot(*x)
    return tuple(v/t for v in x)
def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
lines={}
for v in q[3]:
    j,k=struct.unpack_from('<HH',b,v[3])
    for j,k in ((j,k),(k,j)):
        if j!=k and max(j,k)<len(pts) and math.dist(unit(sub(pts[k],pts[j])),direction)<1e-12:
            lines.setdefault((j,k),[]).append(u32(b,v[1]+4))
arcs={}
for (j,k),aliases in lines.items():
    for v in q[4]:
        x,y=struct.unpack_from('<HH',b,v[3])
        i=u16(b,v[2])
        if max(x,y,i)>=len(pts) or k not in (x,y):
            continue
        t=y if x==k else x
        if math.dist(unit(cross(normal,sub(pts[k],pts[i]))),direction)>1e-12:
            continue
        assert abs(math.dist(pts[k],pts[i])-math.dist(pts[t],pts[i]))<1e-12
        arcs.setdefault((j,k,i,t),[]).append(u32(b,v[1]+4))
(u,v,w,y),=[key for key in arcs]
r=math.dist(pts[v],pts[w]);L=math.dist(pts[u],pts[v])
arc_angle=math.acos(sum(a*b for a,b in zip(unit(sub(pts[v],pts[w])),unit(sub(pts[y],pts[w])))))
assert L<5*step and 7*step<L+r*arc_angle
# Frame coordinates are passed directly to the local check; its result retains only lengths and errors.
print(json.dumps(dict(file=f['sha'],referenceWord=ref,sketch=sketch,planeWord=placement,planeID=plane_id,
                      lineLabels=lines[(u,v)],arcLabels=arcs[(u,v,w,y)],lineSlots=[u,v],
                      arcSlots=[v,y,w],start=pts[u],join=pts[v],centre=pts[w],
                      length=L,radius=r,arcAngle=arc_angle,normal=normal,step=step,direction=direction)))
