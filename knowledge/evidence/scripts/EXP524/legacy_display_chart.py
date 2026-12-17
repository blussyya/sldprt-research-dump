"""EXP-524. Test the paired scalar arrays as coordinates on saved display faces."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import json
import struct
import sys

import numpy as np

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,190,340)]
from arrays import inputs
from expanded_face_arrays import expansion
from prefixes import arr


def position_groups(xyz,u,v,g,name):
    bins=defaultdict(list)
    for j,uv in enumerate(zip(u,v)):
        bins[uv].append(j)
    for indices in bins.values():
        if len(indices)<=1:
            continue
        g[name+'Groups']+=1
        g[name+'Rows']+=len(indices)
        span=float(np.linalg.norm(np.ptp(xyz[indices],axis=0)))
        g[name+'Within1nm']+=span<=1e-9
        g[name+'Within1um']+=span<=1e-6


def orientation(u,v,t,area,eligible,g,name):
    a=u[t+1]-u[t]; b=v[t+1]-v[t]
    c=u[t+2]-u[t]; d=v[t+2]-v[t]
    uv=a*d-b*c
    valid=eligible & (np.abs(uv)>1e-12)
    positive=int(np.sum(valid & (uv*area>0)))
    negative=int(np.sum(valid & (uv*area<0)))
    total=positive+negative
    g[name+'Triangles']+=total
    g[name+'Positive']+=positive
    g[name+'Negative']+=negative
    g[name+'SameSignAsMajority']+=max(positive,negative)
    if total>=6:
        g[name+'FaceAt995PerMille']+=max(positive,negative)*1000>=995*total
    return max(positive,negative)/total if total else 0,total


def run(root,maps,reader,ranges):
    wanted=defaultdict(list)
    for d,i,j,code,a,z,limit,rows in json.loads(gzip.decompress(ranges.read_bytes())):
        fields={label:(p,q) for p,q,label in rows}
        if 'firstScalars' in fields:
            wanted[d,i,j].append((a,z,fields))
    by=defaultdict(Counter)
    outputs=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        for s in f['streams']:
            i=s['id']
            for j,part in enumerate(s['parts']):
                if not (faces:=wanted.pop((d,i,j),[])):
                    continue
                b=expansion(s,part,reader)
                for a,z,fields in faces:
                    g=Counter()
                    g['faces']+=1
                    h,strips=arr(b,a,z,4,8)
                    k,n=arr(b,h,z,12,100)
                    _,nn=arr(b,k,z,12,100)
                    assert n==nn
                    xyz=np.frombuffer(b,'<f4',3*n,h+16).astype('f8').reshape(n,3)
                    normals=np.frombuffer(b,'<f4',3*n,k+16).astype('f8').reshape(n,3)
                    lo,hi=fields['firstScalars']
                    u0,v0=fields['secondScalars']
                    assert hi-lo==v0-u0==16+4*n
                    u=np.frombuffer(b,'<f4',n,lo+16).astype('f8')
                    v=np.frombuffer(b,'<f4',n,u0+16).astype('f8')
                    assert np.isfinite(u).all() and np.isfinite(v).all()
                    t=[]; offset=0
                    for count in struct.unpack_from(f'<{strips}I',b,a+16):
                        t.extend(range(offset,offset+count-2))
                        offset+=count
                    assert offset==n
                    t=np.asarray(t,dtype='int64')
                    cross=np.cross(xyz[t+1]-xyz[t],xyz[t+2]-xyz[t])
                    normals0=(normals[t]+normals[t+1]+normals[t+2])/3.
                    area=np.sum(cross*normals0,axis=1)
                    magnitude=np.linalg.norm(cross,axis=1)
                    eligible=(magnitude>1e-15)&(np.abs(area)>.7*magnitude)
                    frac,n0=orientation(u,v,t,area,eligible,g,'stored')
                    shift,ctl=orientation(np.roll(u,1),np.roll(v,1),t,area,eligible,g,'shiftBoth')
                    orientation(np.roll(u,1),v,t,area,eligible,g,'shiftFirst')
                    position_groups(xyz,u,v,g,'storedRepeats')
                    position_groups(xyz,np.roll(u,1),np.roll(v,1),g,'shiftedRepeats')
                    pass_ori=n0>=6 and frac>=.995 and (not ctl or frac>shift+.02)
                    repeats=g['storedRepeatsGroups']
                    pass_groups=(repeats>=3 and g['storedRepeatsWithin1nm']==repeats
                                 and g['shiftedRepeatsWithin1um']/repeats<.1)
                    yes=pass_ori or (pass_groups and n0>0 and frac>=.9)
                    g['orientationControlPass']+=pass_ori
                    g['repeatControlPass']+=pass_groups
                    g['bothControlsPass']+=pass_ori and pass_groups
                    g['coordinatesChecked']+=yes
                    g['checkedCoordinateBytes']+=8*n if yes else 0
                    outputs.append([d[:8],i,j,code,a,z,n,lo+16,hi,u0+16,v0,yes,g])
                    by[code].update(g)
    assert not wanted
    return dict(totals=sum(by.values(),Counter()),byCode=by,ranges=sorted(outputs))


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
