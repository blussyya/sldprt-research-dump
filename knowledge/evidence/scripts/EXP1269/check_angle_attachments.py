"""Check three stored anchors against independently typed angles."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/'EXP183'))
from arrays import inputs

F=struct.Struct('<d')
XYZ=struct.Struct('<3d')
SHIFTS=(-4,-2,2,4)
DIST=1e-9
ANGLE=1e-9


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    a0,a1,a2=a
    b0,b1,b2=b
    return (a1*b2-a2*b1,a2*b0-a0*b2,a0*b1-a1*b0)


def difference(a,b):
    return tuple(x-y for x,y in zip(a,b))


def trial(data,p,z,value):
    points=[XYZ.unpack_from(data,p+i*24) for i in range(3)]
    if any(not math.isfinite(x) or abs(x)>100 for point in points for x in point):
        return None
    normal=XYZ.unpack_from(data,z+48)
    translation=XYZ.unpack_from(data,z+72)
    u,v=(difference(a,points[2]) for a in points[:2])
    if min(math.hypot(*u),math.hypot(*v))<=DIST:
        return None
    plane=max(abs(dot(p,normal)+translation[2]) for p in points)
    w=cross(u,v)
    d=dot(u,v)
    theta=math.atan2(math.hypot(*w),d)
    phi=math.atan2(dot(w,normal),d)%math.tau
    return dict(coplanar=plane<=DIST,
                equalArms=abs(math.hypot(*u)-math.hypot(*v))<=DIST,
                minor=abs(theta-value)<=ANGLE,
                reflex=abs(math.tau-theta-value)<=ANGLE,
                positiveNormal=abs(phi-value)<=ANGLE,
                negativeNormal=abs((math.tau-phi)%math.tau-value)<=ANGLE)


def run(root,maps,pairs,units,out):
    P=json.loads(pairs.read_text())['rows']
    T={(r['file'],r['stream'],r['at']):r for r in json.loads(units.read_text())['rows']}
    W=defaultdict(list)
    for r in P:
        k=r['file'],r['stream'],r['at']
        t=T.get(k)
        if t and ('Angle' in t['pmi'] or t['keyword']==['angle']):
            W[k[:2]].append(r)
    totals=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            for q in W.pop((h,i),()):
                p,z,a,mode=q['at'],q['frame'],q['left'],q['mode']
                v=abs(F.unpack_from(b,a-8)[0])
                t=totals[mode]
                t['typed']+=1
                result=trial(b,p,z,v)
                if result is None:
                    t['degenerateOrNonfinite']+=1
                    rows.append(dict(file=h,stream=i,code=c,at=p,mode=mode,admitted=False,degenerate=True))
                    continue
                t.update(q for q,x in result.items() if x)
                signed=result['positiveNormal'] or result['negativeNormal']
                geometry=result['minor'] or result['reflex']
                hit=result['equalArms'] and geometry
                t['eitherNormal']+=signed
                t['eitherAngle']+=geometry
                t['angleOnPlane']+=result['coplanar'] and geometry
                t['angleWithEqualArms']+=hit
                shifts=[]
                plane_shifts=[]
                for j in SHIFTS:
                    r=trial(b,p+j,z,v)
                    shifts.append(bool(r and r['equalArms'] and (r['minor'] or r['reflex'])))
                    plane_shifts.append(bool(r and r['coplanar'] and (r['minor'] or r['reflex'])))
                t['shiftedAngleWithEqualArms']+=sum(shifts)
                t['shiftedAngleOnPlane']+=sum(plane_shifts)
                rows.append(dict(file=h,stream=i,code=c,at=p,mode=mode,admitted=hit,shifted=shifts,**result))
    assert not W
    out.write_text(json.dumps(dict(totals=totals,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(totals,sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
