"""Read D1 and the repeated signed displacement in the checked extrusion."""
from collections import defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE / f'EXP{n}') for n in (183,203,458)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from named_scalars import generic


def main(root,maps,source):
    data=json.loads(source.read_text())['rows']
    wanted={(r['file'],r['stream']):r for r in data if r['owner']==139}
    out=[]
    for f in inputs(root,maps):
        h=f['sha']
        if not any(d==h for d,i in wanted):
            continue
        k=next(r for r in f['streams']if r['type']in ('KeyWords','KeyWords__ZLB'))
        names={(int(x.get('id')),x.get('Name'))for x in xml(k)if x.get('id')and x.get('Name')}
        for s in f['streams']:
            row=wanted.pop((h,s['id']),None)
            if row is None:
                continue
            b=s['data'];tag=features_tag(b)
            F=[(a,i)for a,z,i,n in candidates(b,tag)if (i,n)in names]
            a,=[p for p,j in F if j==139]
            z=min(p for p,j in F if p>a)
            q,=[r for r in generic(b,tag,f['version'])if a<r[0]<z and r[-2]=='D1' and r[-1]=='D']
            p=q[2]
            value=struct.unpack_from('<d',b,p)[0]
            assert a+1808==p and value>0
            expected=tuple(-value*x for x in row['normal'])
            start,first,second=(struct.unpack_from('<3d',b,a+d)for d in (2174,2198,2222))
            assert math.hypot(*start)<=1e-12 and math.dist(first,expected)<=1e-12
            assert math.dist(first,second)<=1e-12
            shifts=[math.dist(struct.unpack_from('<3d',b,a+2198+d),expected)<=1e-12 for d in (-4,-2,2,4)]
            assert not any(shifts)
            near=sum(x*y for x,y in zip(start,row['normal']))
            far=sum(x*y for x,y in zip(first,row['normal']))
            out.append(dict(file=h,stream=s['id'],feature=139,depthAt=p,depthMetres=value,
                            startCandidate=a+2174,vectorAt=[a+2198,a+2222],
                            nearLevel=near,farLevel=far,deltaError=math.dist(first,expected),
                            sameVector=b[a+2198:a+2222]==b[a+2222:a+2246],shifted=shifts))
    assert not wanted and len(out)==4
    print(json.dumps(out,sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
