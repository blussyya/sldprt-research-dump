"""Read blind-extrusion direction and offsets without native or display data."""
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE / f'EXP{n}')for n in (183,203,330,458)]
from arrays import inputs
from external_document_spans import declaration
from feature_nodes import candidates, features_tag, xml
from named_scalars import generic

END=declaration('moEndSpec_c')
SCOPE={
    '4803f393': {9: (493,574,738,844,1123)},
    'c613782b': {i: (139,) for i in (12,18,24,30)},
}


def main(root,maps):
    rows=[]
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        scope=SCOPE.get(h[:8])
        if not scope:
            continue
        k=next(s for s in f['streams']if s['type'] in ('KeyWords','KeyWords__ZLB'))
        names={(int(x.get('id')),x.get('Name'))for x in xml(k)if x.get('id') and x.get('Name')}
        for s in f['streams']:
            i=s['id']
            owners=scope.get(i)
            if not owners:
                continue
            b=s['data'];tag=features_tag(b)
            L=[(a,j)for a,_,j,n in candidates(b,tag)if (j,n)in names]
            p=b.index(END)+len(END)
            template=b[p:p+28]
            stats=list(generic(b,tag,code))
            for owner in sorted(owners):
                a,=[a for a,j in L if j==owner]
                end=min(q for q,_ in L if q>a)
                shapes=[]
                for q in range(a,end-28):
                    s0=struct.unpack_from('<H',b,q-2)[0]
                    if not 0x8000<=s0<0xffff:
                        continue
                    if b[q:q+10]!=template[:10] or b[q+14:q+20]!=template[14:20] or b[q+24:q+28]!=template[24:28]:
                        continue
                    mode,companion=struct.unpack_from('<II',b,q+16)
                    reverse=struct.unpack_from('<I',b,q+10)[0]
                    if b[q+2]==1 and mode==0 and reverse in (0,1):
                        shapes.append([q,s0,reverse,companion])
                ((q,short,reverse,companion),)=shapes
                fields={n:[p for a0,_,p,j,u in stats if a<a0<end and j==n and u=='D']for n in ('D1','D19')}
                d1,=fields['D1']
                d19=fields['D19']
                assert len(d19)<=1 and d1-q in (727,731) and (not d19 or d19[0]>d1)
                mag=struct.unpack_from('<d',b,d1)[0]
                offset=struct.unpack_from('<d',b,d19[0])[0]if d19 else 0
                assert math.isfinite(mag) and math.isfinite(offset) and mag>0 and offset>=0
                sign=(-1)**reverse
                near,far=sign*offset,sign*(offset+mag)
                shifted=[struct.unpack_from('<I',b,q+x)[0]for x in (8,12)]
                rows.append(dict(file=h,stream=i,owner=owner,code=code,header=q,shortTag=short,
                                 directionAt=q+10,reverse=reverse,alternateDirectionWords=shifted,
                                 companion=companion,depthAt=d1,depthMetres=mag,offsetAt=d19,
                                 offsetMetres=offset,nearLevel=near,farLevel=far))
    assert len(rows)==9
    print(json.dumps(sorted(rows,key=lambda r:(r['file'],r['stream'],r['owner'])),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
