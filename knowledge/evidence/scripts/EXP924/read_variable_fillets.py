"""EXP-924. Read the repeated centers and radii of the older variable fillet."""
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP921'))
from read_radius_candidates import read, inputs, candidates, features_tag


def variable(root,maps):
    R=[q for q in read(root,maps,BASE/'EXP920'/'checked-original.json.xz','original')if q['owner']==651]
    assert [r['name']for r in R]==['D0',*(f'D0{i}'for i in range(1,10))]
    sha,={q['file']for q in R}
    stream,={q['stream']for q in R}
    f0=next(f for f in inputs(root,maps)if f['sha']==sha)
    b=next(s['data']for s in f0['streams']if s['id']==stream)
    F=list(candidates(b,features_tag(b)))
    start,=[p for p,_,i,_ in F if i==651]
    end=next(p for p,*_ in F if p>start)
    label=b'VarFillet_c'
    assert b[start-len(label):start]==label
    rows=[]
    for i,q in enumerate(R):
        a=q['valueAt']
        assert start<a<end and a==q['nominalAt']+4
        assert b[a+29:a+53]==b[a+53:a+77]
        r=struct.unpack_from('<d',b,a)[0]
        offsets=[205,439,463]if q['name']=='D01'else [277,511,535]
        hi=R[i+1]['record']if i+1<len(R)else end
        assert a+max(offsets)+8<hi and all(b[a+p:a+p+8]==b[a:a+8]for p in offsets)
        assert r==q['value'] and struct.unpack_from('<H',b,a-20)[0]==48+i
        rows.append(dict(name=q['name'],valueAt=a,radius=r,centre=struct.unpack_from('<3d',b,a+29),
                         centreOffsets=[a+29,a+53],repeatOffsets=[a+k for k in offsets],word48PlusAt=a-20,
                         ordinal=48+i))
    return dict(file=sha,stream=stream,owner=651,scope=[start,end],rows=rows)


if __name__=='__main__':
    print(json.dumps(variable(*map(Path,sys.argv[1:]))))
