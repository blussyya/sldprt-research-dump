"""EXP-792. Predict four cylinder axis lines before reading the native geometry."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP791'))
sys.path.insert(0,str(BASE/'EXP225'))
from verify_edge_bend_frames import cross,dot,sub
from placements import inputs,planes

BAR=1e-9
ORIENT=1e-12


def construct(position,normal,datum,vertical,outer,inner,theta,k):
    axial=dot(sub(position,datum),vertical)
    gap=(inner+k*(outer-inner))*theta-outer
    z=axial-math.copysign(outer,axial)
    c=dot(normal,vertical)
    denom=1-c*c
    if denom<ORIENT:
        return None
    u=(gap-c*z)/denom
    v=(z-c*gap)/denom
    point=tuple(p-u*n-v*h for p,n,h in zip(position,normal,vertical))
    axis=cross(normal,vertical)
    scale=math.hypot(*axis)
    return point,tuple(a/scale for a in axis),inner,outer


def assign(prediction,axes):
    if prediction is None:
        return []
    start,axis,inner,outer=prediction
    found=[]
    for j,((owner,point,direction),r) in enumerate(axes):
        if len(r)!=2 or abs(abs(dot(axis,direction))-1)>ORIENT:
            continue
        separation=math.hypot(*cross(sub(point,start),axis))
        radius=max(abs(r[0]-inner),abs(r[1]-outer))
        if max(separation,radius)<=BAR:
            found.append((j,separation,radius))
    return found


def main(root,maps,raw_native,dest):
    prev=json.loads((BASE/'EXP791'/'verified-edge-bend-frames.json').read_text())
    templates=json.loads((BASE/'EXP790'/'verified-template-radii.json').read_text())
    id=prev['id']
    q,=[r for r in templates['rows'] if r['id']==id]
    f=next(x for x in inputs(root,maps) if x['sha'][:8]==id)
    fs=next(x for x in f['streams'] if x['id']==prev['stream'])
    lw=next(x for x in f['streams'] if x['name']==fs['name'].replace('-ResolvedFeatures','-LWDATA'))
    b=fs['data']
    by_plane=planes(lw,14000)
    origin,z,*_=by_plane[2]
    wrong_origin,wrong_n,*_=by_plane[4]
    coefficient=struct.unpack_from('<d',b,q['template'][5])[0]
    assert coefficient==0.5
    branches=[]
    fields=[]
    for fid,r_off,a_off,m_off,_ in prev['rows']:
        inner,=struct.unpack_from('<d',b,r_off)
        theta,=struct.unpack_from('<d',b,a_off)
        n=struct.unpack_from('<9d',b,m_off)[2::3]
        T=struct.unpack_from('<3d',b,m_off+72)
        w=b[r_off+31:r_off+55]
        assert w==b[r_off+55:r_off+79]
        assert struct.unpack_from('<d',b,m_off+96)[0]==1
        landmark=struct.unpack('<3d',w)
        raw_outer=abs(dot(sub(landmark,origin),z))
        assert raw_outer>inner>0
        model=construct(T,n,origin,z,raw_outer,inner,theta,coefficient)
        controls=(
            construct(T,n,wrong_origin,wrong_n,raw_outer,inner,theta,coefficient),
            construct(T,n,origin,z,raw_outer+1e-6,inner,theta,coefficient),
            construct(T,n,origin,z,raw_outer,inner,theta,coefficient-0.1),
            construct(T,n,origin,z,raw_outer,q['template'][4],theta,coefficient),
        )
        branches.append((fid,r_off,m_off,raw_outer-inner,model,controls))
        for off in (31,55):
            fields.append([id,fs['id'],r_off+off,r_off+off+24,'sheetEdgeBend.outerRadiusWitness'])
    # Native data enters only after the four predictions and controls are fixed.
    ((d,code,native),)=list(map(json.loads,raw_native.read_text().splitlines()))
    assert (d,code)==(id,14000)
    samples=[q for q in native if q[3]['hits']]
    assert len(samples)==3
    counts=Counter()
    output=[]
    for fid,r_off,m_off,thick,model,controls in branches:
        findings=[]
        for _,_,stage,obs in samples:
            found,=assign(model,obs['axes'])
            for bug in controls:
                assert not assign(bug,obs['axes'])
            findings.append([stage,*found])
            counts['predictedAxes']+=1
            counts['controlMisses']+=len(controls)
        output.append([fid,r_off+31,r_off+55,m_off,thick,findings])
    assert len(output)==4 and counts['predictedAxes']==12
    for stage in (v[2] for v in samples):
        assert len({i for _,_,_,_,_,A in output for n,i,_,_ in A if n==stage})==4
    dest.write_text(json.dumps(dict(id=id,stream=fs['id'],datum=2,counts=counts,rows=output,fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
