"""EXP-914. Read the radius and factor in each checked flange's sheet-body template."""
from pathlib import Path
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,906,911):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import inputs,features_tag,short
from read_sheet_body_lists import read as tables
from read_owned_flat_rectangles import read as boxes


def read(root,maps):
    select={x['file']:x for x in json.loads((P/'EXP880'/'checked-native.json').read_text())}
    parents={t['file']:t for t in tables(root,maps)['lists'] if t['file'] in select}
    shapes={t['file']:t for t in boxes(root,maps) if t['file'] in select}
    rows=[]
    for f in inputs(root,maps):
        if f['sha'] not in parents:
            continue
        t=parents[f['sha']]
        planted=select[f['sha']]
        initial=planted['earlier']['atom']
        atom=planted['later']['atom']
        owner=planted['owner']
        q,=[x for x in t['rows']if x['atom']==atom and x['owner']==owner]
        v,=[x for x in shapes[f['sha']]['resolved']if x['atom']==atom and x['modifier']==owner]
        before,=[x for x in shapes[f['sha']]['resolved']if x['atom']==initial]
        b=f['streams'][t['stream']]['data']
        records={(a,k):struct.unpack_from('<d',b,a)[0]
                 for _,_,a,k in short(b,features_tag(b),f['version'])}
        lo=q['feature']
        lo_name=lambda name: sorted(a for a,k in records if k==name and lo<a<lo+4500)
        radiusAt,=lo_name('D1')
        at,=lo_name('D2')
        assert radiusAt<at
        K=records[at,'D2']
        R=records[radiusAt,'D1']
        assert K==.125 and abs(R-planted['signedAxisOffset'])<1e-15
        rows.append(dict(file=f['sha'],stream=t['stream'],version=f['version'],atom=atom,
                         owner=owner,template=q['template'],factor=K,factorAt=at,
                         radiusMetres=R,radiusAt=radiusAt,earlierWidthMetres=before['widthsMetres'],
                         widthMetres=v['widthsMetres'],box=v['body']))
    assert len(rows)==3
    return sorted(rows,key=lambda x:x['file'])


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
