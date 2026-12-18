"""EXP-918. Read the two shorter-stride placements on each legacy flat box."""
from pathlib import Path
import json
import math
import os
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,911,913):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import inputs
from read_owned_flat_rectangles import read as boxes
from read_empty_flat_box_arrays import read as empties


def read(root,maps,details=False):
    wanted={(r['file'],r['stream']):r for r in boxes(root,maps,details=details) if r['save']==7000}
    empty={(r['file'],r['stream']):r['empty'] for r in empties(root,maps) if r['save']==7000}
    rows=[]
    for f in inputs(root,maps):
        for s in f['streams']:
            r=wanted.pop((f['sha'],s['id']),None)
            if r is None:
                continue
            b=s['data']
            records=[(q,True)for q in r['resolved']]+[(q,False)for q in empty.pop((f['sha'],s['id']))]
            for q,present in records:
                start=q['body'] if present else q['header']
                a=start+(1740 if present else 682)
                z=a+167
                assert b[a-1]==b[z-1]==1
                assert b[a:a+104]==b[z:z+104] and b[a:a+104]!=b[a+173:a+277]
                assert b[a:a+104]!=b[z-2:z+102] and b[a:a+104]!=b[z+2:z+106]
                V=struct.unpack_from('<13d',b,a)
                R=[V[i:i+3]for i in (0,3,6)]
                assert V[-1]==1 and all(math.isfinite(x)for x in V)
                assert max(abs(sum(x*y for x,y in zip(R[i],R[j]))-(i==j))for i in range(3)for j in range(3))<1e-12
                row=dict(file=f['sha'],stream=s['id'],version=f['version'],atom=q['atom'],owner=q['modifier'],
                         box=start,hasRectangle=present,first=a,second=z,frameFlag=1,scale=1,
                         identity=tuple(V[:9])==(1,0,0,0,1,0,0,0,1),
                         translationPositiveZero=b[a+72:a+96]==bytes(24))
                if details:
                    row.update(referenceCorners=q.get('referenceCorners'),matrix=R,translation=V[9:12])
                rows.append(row)
    assert not wanted and not empty and len(rows)==20
    assert sum(r['hasRectangle']for r in rows)==8
    return sorted(rows,key=lambda r:(r['file'],r['stream'],r['box']))


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:]),details=os.environ.get('NATIVE')=='1'),indent=2))
