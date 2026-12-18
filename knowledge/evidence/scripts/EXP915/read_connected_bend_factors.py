"""EXP-915. Read the factor on each linked body before unfolding its native faces."""
from pathlib import Path
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,906,912):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import candidates,features_tag,inputs,short
from read_sheet_body_lists import read as tables
from read_compact_flat_frames import read as placements


def read(root,maps):
    table,=[r for r in tables(root,maps)['lists'] if r['file'].startswith('49282cec')]
    frames=[q for q in placements(root,maps)['rows'] if q['file']==table['file']]
    assert set(q['owningAtom']for q in frames)==set(q['atom']for q in table['rows'])
    f,=[f for f in inputs(root,maps)if f['sha']==table['file']]
    s=f['streams'][table['stream']]
    b=s['data']
    typ=features_tag(b)
    nodes=list(candidates(b,typ))
    values=[(q,n,struct.unpack_from('<d',b,q)[0])for _,_,q,n in short(b,typ,f['version'])]
    rows=[]
    for q in table['rows']:
        a=q['feature']
        z=next(x[0]for x in nodes if x[0]>a)
        (d2,_,K),=[v for v in values if a<v[0]<z and v[1]=='D2']
        (d6,_,other),=[v for v in values if a<v[0]<z and v[1]=='D6']
        assert K==.125 and other==.5
        rows.append(dict(atom=q['atom'],owner=q['owner'],template=q['template'],
                         factorAt=d2,factor=K,D6At=d6,D6=other))
    return dict(file=f['sha'],stream=s['id'],rows=rows)


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
