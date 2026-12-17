"""Check the signed axis preceding a cylinder source reference."""
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,268,567)]
from arrays import inputs
from topology_naming_rows import naming

T=1e-9


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def axis(b,a):
    if a<112:
        return
    v=struct.unpack_from('<14d',b,a-112)
    if not all(math.isfinite(x) and abs(x)<1000 for x in v):
        return
    start,end=v[:3],v[3:6]
    d1,d2=v[6:8]
    direction,origin=v[8:11],v[11:14]
    if abs(math.hypot(*direction)-1)>1e-12 or math.dist(start,end)<1e-7:
        return
    for target,length in ((start,-d1),(end,d2)):
        check=[x+length*y for x,y in zip(origin,direction)]
        if math.dist(target,check)>T:
            return
    return origin,direction,[start,end]


def main(root,maps,layout,earlier,out):
    W=defaultdict(dict)
    H=Counter()
    for r in json.loads(layout.read_text())['rows']:
        if r[10] is not None:
            W[r[0],r[1]][r[3]]=(r[8],None)
    if earlier.exists():
        for d,i,fields in json.loads(lzma.decompress(earlier.read_bytes())):
            a=fields[0][0]
            p=fields[1][1]+2
            copy=next(v[0] for v in fields[1:] if v[2]=='copyClassTag')
            W[d,i][a]=(p,copy)
    rows=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            for a,(p,copy) in W[d[:8],i].items():
                geometry=axis(b,a)
                if not geometry:
                    continue
                o,D,ends=geometry
                H['checks']+=1
                H['axisOneByteShift']+=sum(axis(b,a+q) is not None for q in (-1,1))
                key=naming(b,p+38)
                assert key is not None
                rows.append([d,i,c,s['name'],a,p,o,D,ends,copy,key])
    out.write_text(json.dumps(sorted(rows),separators=(',',':'))+'\n')
    print(json.dumps(H,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
