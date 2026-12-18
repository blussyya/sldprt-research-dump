"""EXP-791. Check four version-14000 bend frames against native cylinder axes."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP790'))
from verify_template_radii import f64, inputs, read_parameter

BAR=1e-9
ROT=1e-12
FRAME_OFFSETS=(7830,7724,7724,7724)
ANGLE_OFFSETS=(2201,2136,2136,2136)


def dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def sub(x,y):
    return tuple(a-b for a,b in zip(x,y))


def cross(x,y):
    return x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]


def valid_error(normal,trans,ax,inner,theta,coefficient):
    (_,point,axis),radius=ax
    if abs(dot(normal,axis))>ROT:
        return None
    lo,hi=radius
    if abs(lo-inner)>BAR:
        return None
    thick=hi-lo
    theoretical=(inner+coefficient*thick)*theta-(inner+thick)
    return abs(dot(sub(trans,point),normal)-theoretical)


def main(root,maps,replay,path):
    ((d,code,native),)=list(map(json.loads,replay.read_text().splitlines()))
    assert (d,code)==('86514282',14000)
    prior=json.loads((BASE/'EXP790'/'verified-template-radii.json').read_text())
    template,=[q for q in prior['rows'] if q['id']==d]
    offsets=template['overrides']
    proof,fields,counts=[],[],Counter()
    f=next(p for p in inputs(root,maps) if p['sha'][:8]==d)
    s=next(s for s in f['streams'] if s['id']==template['stream'])
    b=s['data']
    mark=lambda a,z,k:fields.append([d,s['id'],a,z,k])
    k=struct.unpack_from('<d',b,template['template'][5])[0]
    assert k==0.5
    qualified=[q for q in native if q[3]['hits']]
    assert len(qualified)==3
    observed={}
    for (feature,node,radius_offset,favorite),frame_off,theta_off in zip(offsets,FRAME_OFFSETS,ANGLE_OFFSETS):
        pos=radius_offset+frame_off
        theta_at,theta=read_parameter(b,radius_offset+theta_off-2,'D4')
        assert abs(theta-math.pi/2)<=ROT
        assert b[pos-1]==1 and b[pos+96:pos+104]==f64(1.0)
        m=struct.unpack_from('<9d',b,pos)
        T=struct.unpack_from('<3d',b,pos+72)
        U=[m[i::3] for i in range(3)]
        assert max(abs(dot(a,b)-(i==j)) for i,a in enumerate(U) for j,b in enumerate(U))<=ROT
        assert abs(dot(cross(U[0],U[1]),U[2])-1.0)<=ROT
        normal=U[2]
        radius=struct.unpack_from('<d',b,radius_offset)[0]
        assert radius==0.0019 and abs(normal[2])<=ROT
        wrong_normal=m[6:9]
        chosen=[]
        for stream,group,stage,measurement in qualified:
            assert len(measurement['axes'])==4
            errors=[(j,valid_error(normal,T,ax,radius,theta,k)) for j,ax in enumerate(measurement['axes'])]
            matches=[(j,x) for j,x in errors if x is not None and x<=BAR]
            (j,x),=matches
            assert j not in observed.setdefault(stage,set())
            observed[stage].add(j)
            controls=[
                (normal,T,theta,k-0.1),
                (normal,T,theta-1e-3,k),
                (normal,tuple(a+1e-6*b for a,b in zip(T,normal)),theta,k),
                (wrong_normal,T,theta,k),
            ]
            for n,T_bug,a,k_bug in controls:
                res=[valid_error(n,T_bug,ax,radius,a,k_bug) for ax in measurement['axes']]
                assert not any(y is not None and y<=BAR for y in res)
            counts['axisAssignments']+=1
            counts['controlMisses']+=len(controls)
            chosen.append([stage,j,x])
        mark(pos,pos+72,'sheetEdgeBend.checkedFrameMatrix')
        mark(pos+72,pos+96,'sheetEdgeBend.checkedFramePosition')
        mark(theta_at,theta_at+8,'sheetEdgeBend.checkedFrameAngle')
        proof.append([feature,radius_offset,theta_at,pos,chosen])
    assert counts['axisAssignments']==12 and all(len(x)==4 for x in observed.values())
    path.write_text(json.dumps(dict(counts=counts,id=d,stream=s['id'],rows=proof,fields=sorted(fields)),
                              indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
