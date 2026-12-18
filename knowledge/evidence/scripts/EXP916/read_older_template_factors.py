"""EXP-916. Read the typed bend factor and competing defaults in three older save codes."""
from pathlib import Path
import json
import struct
import sys

P=Path(__file__).resolve().parents[1]
for n in (183,192,195,906):
    sys.path.insert(0,str(P/f'EXP{n}'))
from parameters import candidates,features_tag,inputs,short
from read_sheet_body_lists import read as tables

MATCH={'636b653d':12000,'86514282':14000,'f6facc43':18000}


def read(root,maps):
    source={q['file']:q for q in tables(root,maps)['lists'] if q['file'][:8] in MATCH}
    out=[]
    for f in inputs(root,maps):
        if f['sha'] not in source:
            continue
        t=source[f['sha']]
        assert f['version']==MATCH[f['sha'][:8]]
        b=f['streams'][t['stream']]['data']
        tag=features_tag(b)
        features=list(candidates(b,tag))
        values=[(q,n,struct.unpack_from('<d',b,q)[0])for _,_,q,n in short(b,tag,f['version'])]
        rows=[]
        for q in t['rows']:
            lo=q['feature']
            z=next(x[0]for x in features if x[0]>lo)
            data={n:(at,val)for at,n,val in values if lo<at<z}
            factorAt,K=data['D2']
            competingAt,other=data['D6']
            assert K==other==.5
            otherLength=data.get('D7')
            rows.append(dict(owner=q['owner'],atom=q['atom'],template=q['template'],factor=K,
                             factorAt=factorAt,other=other,otherAt=competingAt,defaultRadius=data['D1'],
                             otherLengthD7=otherLength))
        out.append(dict(file=f['sha'],stream=t['stream'],save=f['version'],rows=rows))
    assert len(out)==3 and sum(len(q['rows'])for q in out)==11
    return sorted(out,key=lambda r:r['file'])


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
