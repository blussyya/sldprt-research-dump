"""Read and check two-line reference planes and their named axis links."""
import bisect
from collections import Counter
import json
import math
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/'EXP183'),str(B/'EXP203')]
from arrays import inputs
from feature_nodes import body,candidates,clock,features_tag

def decl(name):
    v=name.encode()
    return struct.pack('<3H',65535,1,len(v))+v

def vec(b,a):
    return struct.unpack_from('<3d',b,a)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def unit(v):
    return tuple(x/math.hypot(*v) for x in v)

L=decl('moConstraintCoincTwoLinesRefplaneData_c')
S=decl('moSurfaceAxisData_c')
C=[decl(n) for n in ('moConstraintRefplaneInterfaceData_c','moRefPlaneCoincidentGeom_c',
                     'moLineRef_w','moCompRefAxis_c')]
TEMP=decl('moTempAxisRef_w')
I=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
T=1e-9

root,maps=map(Path,sys.argv[1:3])
geometry='--geometry' in sys.argv[3:]
rows=[]
counts=Counter()
for f in inputs(root,maps):
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']
        if L not in b:
            continue
        code=f['version']
        nodes=sorted(candidates(b,features_tag(b)))
        offsets=[a for a,_,_,_ in nodes]
        for m in re.finditer(re.escape(L),b):
            p=m.start()
            counts['declarations']+=1
            k=bisect.bisect_left(offsets,p)-1
            if k<0 or k+1>=len(nodes):
                counts['unboundedParent']+=1
                continue
            top=nodes[k]
            flag=b[p+93]
            if flag not in (0,1):
                counts['unknownRotationFlag']+=1
                continue
            plus=72*flag
            if not all(b.startswith(z,p+a+plus) for z,a in zip(C[:2],(184,225))):
                counts['unknownPoseForm']+=1
                continue
            origin,n=vec(b,p+45),vec(b,p+69)
            R=tuple(vec(b,p+94+8*i) for i in (0,3,6)) if flag else I
            R1=tuple(zip(*R))
            translation=vec(b,p+94+plus)
            scale=struct.unpack_from('<d',b,p+118+plus)[0]
            q=dict(file=f['sha'],stream=s['id'],code=code,at=p,parent=top[2],parentAt=top[0],nextAt=nodes[k+1][0],
                   rotation=flag,translationAt=p+94+plus,scale=scale,interfaceAt=p+184+plus,
                   rowNormalError=math.dist(R[2],n),columnNormalError=math.dist(R1[2],n),
                   rowShiftError=math.dist(tuple(-dot(v,origin) for v in R),translation),
                   columnShiftError=math.dist(tuple(-dot(v,origin) for v in R1),translation),
                   wrongBoundaryMatches=sum(b.startswith(C[0],p+184+plus+h) for h in (-2,-1,1,2)))
            if geometry:
                q.update(origin=origin,normal=n)
            counts['poses']+=1
            if b.startswith(TEMP,p+257+plus):
                q['kind']='temporary axis'
            elif b.startswith(C[2],p+257+plus):
                q['kind']='line'
            else:
                q['kind']='unassigned reference class'
            if plus or not b.startswith(C[3],p+274):
                counts[q['kind']]+=1
                rows.append(q)
                continue
            marks=bytes.fromhex('c7cfffffc7cfffff')
            if not all(b.startswith(marks,p+a) for a in (374,588)):
                counts['unassigned axis links']+=1
                rows.append(q)
                continue
            q['kind']='named axes'
            refs=[]
            for j in (0,214):
                a=p+340+j
                ref,stamp=struct.unpack_from('<II',b,a)
                prior=[i for i,v in enumerate(nodes[:k]) if v[2]==ref]
                if len(prior)!=1:
                    counts['missing axis node']+=1
                    break
                i=prior[0]
                src,end,_,_=nodes[i]
                pos=src+299
                literal=b.startswith(S,pos)
                if not literal and not 0x8000<=struct.unpack_from('<H',b,pos)[0]<0xffff:
                    counts['unassigned source class']+=1
                    break
                data=pos+(len(S) if literal else 2)
                u0,u1=vec(b,data),vec(b,data+24)
                if math.dist(u0,u1)<=T:
                    counts['zero axis length']+=1
                    break
                v,w=vec(b,p+414+j),vec(b,p+438+j)
                source_clock,error=body(b,end,nodes[i+1][0],code)
                seconds=clock(b,source_clock[2]+46) if not error else None
                g=dict(axis=ref,stamp=stamp,indexedSeconds=seconds,reference=a,sourceAt=src,axisDataAt=data,
                       literal=literal,pointAt=p+414+j,directionAt=p+438+j,pointCopied=b[p+414+j:p+438+j]==b[data:data+24],
                       pointError=math.dist(v,u0),directionError=math.dist(w,unit(sub(u1,u0))),
                       planeError=abs(dot(n,sub(u0,origin))))
                if geometry:
                    g.update(point=v,direction=w)
                refs.append((g,u0,unit(sub(u1,u0))))
            q['refs']=[g for g,_,_ in refs]
            if len(refs)==2:
                a,d=refs[0][1:]
                c,e=refs[1][1:]
                n1=unit(cross(d,sub(c,a)))
                expected_origin=tuple(u*dot(a,n1) for u in n1)
                q.update(parallelError=math.hypot(*cross(d,e)),normalError=math.dist(n,n1),
                         reversedNormalError=math.dist(n,tuple(-u for u in n1)),poseOriginError=math.dist(origin,expected_origin))
                counts['named axis pairs']+=1
            rows.append(q)
print(json.dumps(dict(counts=counts,rows=rows),indent=1))
