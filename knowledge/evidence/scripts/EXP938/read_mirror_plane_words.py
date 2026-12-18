"""EXP-938. Read literal mirror nodes and join their reference word with LWDATA."""
from collections import Counter
from pathlib import Path
import json
import struct
import sys

BASE = Path(__file__).resolve().parent.parent
for n in (170,626):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from axis_plane_sources import planes
from names import candidates,features_tag,inputs

CLASS = bytes.fromhex('ffff01001100') + b'moMirrorPattern_c'
LEAD = bytes.fromhex('000080bf') + bytes(14)
TRAIL = bytes(6) + b'\xff\xff'


def read(root,maps):
    seen=set()
    rows=[]
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        lw={s['name']:dict((i,(o,n)) for i,t,o,n in planes(s['data']))
            for s in f['streams'] if s['type']=='Config-N-LWDATA'}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            a=b.find(CLASS)
            if a<0:
                continue
            assert b.count(CLASS)==1
            c,=[r for r in candidates(b,features_tag(b)) if r[0]==a+len(CLASS)]
            start,end,owner,_=c
            p=end+(95 if code<10000 else 99)
            assert b[p-18:p]==LEAD and b[p+4:p+12]==TRAIL
            v,=struct.unpack_from('<I',b,p)
            table=lw.get(s['name'].replace('ResolvedFeatures','LWDATA'),{})
            tests=tuple(struct.unpack_from('<I',b,p+i)[0] in table for i in (-4,4))
            rows.append(dict(file=h,stream=s['id'],code=code,feature=owner,node=start,
                             word=p,id=v,found=v in table,wrongOffsets=tests))
    counts=Counter((r['code'],r['found']) for r in rows)
    return dict(rows=sorted(rows,key=lambda r:(r['file'],r['stream'])),
                counts={str((code,found)):v for (code,found),v in sorted(counts.items())})


if __name__=='__main__':
    print(json.dumps(read(*map(Path,sys.argv[1:])),indent=2))
