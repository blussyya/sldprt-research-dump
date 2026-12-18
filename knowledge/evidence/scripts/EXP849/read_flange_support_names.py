"""EXP-849. Read three archived name copies for each checked flange selection."""
import json
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP170'))
from names import inputs

OLD=(8,12000,80,1486314605,0x8076,121,657,102)
NEW=(9,14000,44,1779254568,0x8034,55,16112,101)
Q={'636b653d':(OLD,[[30962,35285,49166]]),
   '86514282':(NEW,[[117684,131790,177639],[120921,140807,177779],
                    [124108,149718,177919],[127295,158629,178059]])}
S=bytes.fromhex('7dc39425ad49b254')*2


def read(f):
    d=f['sha'][:8]; cfg,groups=Q[d]
    i,save,reference,stamp,tag,doc,state,atom=cfg
    assert f['version']==save
    b=next(s['data'] for s in f['streams'] if s['id']==i and s['type']=='Config-N-ResolvedFeatures')
    result=[]
    for group in groups:
        rows=[]
        for a in group:
            p=b.rfind(S,a-40,a)
            assert a-p==26
            offsets=(0,20,44,64) if save==14000 else ((0,20,44,68) if a==30962 else (0,24,44,68))
            links=[]
            for off in offsets:
                x=a+off
                kind,context,parent,handle,j,t,k=struct.unpack_from('<4H3I',b,x-8)
                assert 0x8000<=kind<0xffff and context==0
                assert (parent,handle,j,t)==(tag,doc,reference,stamp)
                links.append([x,j,t,k,kind])
            rows.append(dict(start=p,links=links))
        result.append(rows)
    return dict(file=f['sha'],stream=i,save=save,earlier=state,atom=atom,owner=reference,groups=result)


def main():
    root,maps=map(Path,sys.argv[1:3])
    out=[read(f) for f in inputs(root,maps) if f['sha'][:8] in Q]
    assert len(out)==2
    print(json.dumps(sorted(out,key=lambda q:q['file']),sort_keys=True,separators=(',',':')))


if __name__=='__main__':
    main()
