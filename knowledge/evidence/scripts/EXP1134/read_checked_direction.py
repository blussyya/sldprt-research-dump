"""Use native cap direction, but the archived D1 magnitude, for one extrusion."""
from collections import defaultdict
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B / f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import xml, candidates, features_tag

OWNER=574


def main(root,maps,source,native):
    data=[r for r in json.loads(source.read_text())['rows']if r['owner']==OWNER]
    depth={tuple(d) for r in data for d in r['depth']if d[2]=='D1'}
    ((node,scalar,term,magnitude),)=depth
    assert magnitude>0
    scope={(r['file'],r['stream'])for r in data}
    (h,i),=scope
    vote=defaultdict(lambda:defaultdict(set))
    for r in json.loads(native.read_text()):
        if (r['file'],r['stream'])!=(h,i)or r['owner']!=OWNER:
            continue
        for q in r['checks']:
            if q['height'] is not None:
                vote[tuple(q['stage']),q['body']][r['selector']].add(q['height'])
    survivor=[]
    for (stage,body),H in vote.items():
        if set(H)!={0,1}or any(len(rows)!=1 for rows in H.values()):
            continue
        a,=H[0];z,=H[1]
        survivor.append([stage,body,a,z])
    assert survivor
    p0,={r[2]for r in survivor}
    p1,={r[3]for r in survivor}
    assert abs(p0)<=1e-9 and abs(abs(p1-p0)-magnitude)<=1e-9
    normal,={tuple(r['normal'])for r in data}
    part=next(f for f in inputs(root,maps)if f['sha']==h)
    b=next(r['data']for r in part['streams']if r['id']==i)
    key=next(s for s in part['streams']if s['type']in ('KeyWords','KeyWords__ZLB'))
    names={(int(x.get('id')),x.get('Name'))for x in xml(key)if x.get('id')and x.get('Name')}
    nodes=[(a,j)for a,_,j,name in candidates(b,features_tag(b))if (j,name)in names]
    a,=[p for p,j in nodes if j==OWNER]
    z=min(p for p,j in nodes if p>a)
    signed=math.copysign(magnitude,p1-p0)
    search=[]
    for p in range(a+24,z-47):
        zero=struct.unpack_from('<3d',b,p-24)
        if not math.hypot(*zero)<=1e-12:
            continue
        v=struct.unpack_from('<6d',b,p)
        for sign in (-1,1):
            x=[sign*t*magnitude for t in normal]
            if math.dist(v[:3],x)<=1e-12 and math.dist(v[3:],x)<=1e-12:
                search.append([p,sign])
    assert len(search)==1 and search[0][1]*signed<0
    # A reversed direction at the same archived length is the control.
    row=dict(file=h,stream=i,owner=OWNER,nearLevel=0.0,farLevel=signed,
             depthAt=scalar,depthMetres=magnitude,nativeLevels=[p0,p1],
             nativePairCount=len(survivor),repeatedVectorAt=search[0][0],repeatedVectorSign=search[0][1],
             vectorAgreesWithCapDirection=False)
    print(json.dumps([row],sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
