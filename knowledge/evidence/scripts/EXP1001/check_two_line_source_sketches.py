"""Recover finite named lines from their own sketch arrays and saved frame."""
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,188,192,203)]
from arrays import inputs,arrays
from feature_nodes import candidates,features_tag
from virtual import recover

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def frame(b,h):
    if b[h-1]!=1:
        return None
    v=struct.unpack_from('<13d',b,h)
    if v[-1]!=1 or not all(math.isfinite(a) for a in v):
        return None
    R=[v[i:i+3] for i in (0,3,6)]
    if not all(abs(dot(a,b)-(i==j))<=1e-12 for i,a in enumerate(R) for j,b in enumerate(R)):
        return None
    return R,v[9:12]

def pick(b,A,R,t,g):
    _,_,points,lines,_,_=A
    uv=[struct.unpack_from('<2d',b,q[3]+2) for q in points]
    ref=g['point']
    direction=g['direction']
    rep=[]
    for j,line in enumerate(lines):
        indices=struct.unpack_from('<HH',b,line[3])
        if max(indices)>=len(uv):
            continue
        world=[tuple(dot(a,sub((*uv[k],0),t))for a in R)for k in indices]
        length=math.dist(*world)
        if not length:
            continue
        errors=[math.hypot(*cross(sub(v,ref),direction))for v in world]
        unit=tuple(v/length for v in sub(world[1],world[0]))
        rep.append(dict(slot=j,indices=indices,length=length,
                        referenceToFirstMetres=math.dist(ref,world[0]),
                        referenceToLastMetres=math.dist(ref,world[1]),
                        axisErrorMetres=max(errors),directionError=math.dist(unit,direction)))
    return rep

root,maps,geometry=map(Path,sys.argv[1:])
W={q['file']:q for q in json.loads(geometry.read_text())['rows']}
out=[]
for f in inputs(root,maps):
    if not (q:=W.pop(f['sha'],None)):
        continue
    b=f['streams'][q['stream']]['data']
    S=list(arrays(b,q['code']))
    extras,_=recover(b,q['code'],S)
    S=sorted(S+[r[0] for r in extras],key=lambda a:a[0])
    N=list(candidates(b,features_tag(b)))
    for ref in q['refs']:
        a=ref['sourceAt']
        here=[j for j,r in enumerate(N) if r[0]==a and r[2]==ref['source']]
        assert len(here)==1 and here[0]+1<len(N)
        z=N[here[0]+1][0]
        A=[v for v in S if a<=v[0]<z]
        assert len(A)==1
        X=A[0]
        h=z-133
        R,t=frame(b,h)
        F=pick(b,X,R,t,ref)
        match=[v for v in F if v['axisErrorMetres']<=1e-9 and v['directionError']<=1e-12]
        reverse=pick(b,X,list(zip(*R)),t,ref)
        wrongShift=pick(b,X,R,tuple(-v for v in t),ref)
        named=struct.unpack_from('<d',b,ref['pointAt']-8)[0]
        out.append(dict(file=f['sha'],stream=q['stream'],code=q['code'],source=ref['source'],
                        featureAt=a,nextNodeAt=z,arrayAt=X[0],arrayEnd=X[1],frameFlagAt=h-1,
                        storedLengthMetres=named,lines=F,match=match,
                        lengthErrorMetres=[abs(v['length']-named)for v in match],
                        frameShiftControls=[h0 for h0 in (-2,2) if frame(b,h+h0)],
                        rowControls=[v['slot']for v in reverse if v['axisErrorMetres']<=1e-9 and v['directionError']<=1e-12],
                        translationSignControls=[v['slot']for v in wrongShift if v['axisErrorMetres']<=1e-9 and v['directionError']<=1e-12]))
assert not W
print(json.dumps(out,indent=1))
