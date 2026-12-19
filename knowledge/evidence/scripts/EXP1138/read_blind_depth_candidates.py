"""Read candidate depth offsets before opening a native body."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,458,593)]
from arrays import inputs
from end_condition_candidates import select
from external_document_spans import declaration
from feature_nodes import candidates,features_tag,xml
from named_scalars import generic

END=declaration('moFromEndSpec_c')


def main(root,maps):
    S=select(root,maps,extra_sketches=True)
    W={(r[1],r[3]):r for r in S['rows']if r[5]==0 and r[11]}
    rows=[];C=Counter()
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if not any(h==d for h,_ in W):
            continue
        kw=next(x for x in f['streams']if x['type']in ('KeyWords','KeyWords__ZLB'))
        K={(int(e.get('id')),e.get('Name')):e.tag for e in xml(kw)if e.get('id')and e.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            r=W.pop((d,i),None)
            if r is None:
                continue
            p=r[4];q=b.index(END,p+24);tag=features_tag(b)
            reverse=struct.unpack_from('<I',b,p+10)[0]
            C['candidate']+=1
            if b[p+2]!=1 or reverse not in (0,1):
                C['wrongEnd']+=1
                continue
            owner,=[j for _,_,j,k in candidates(b,tag)if K.get((j,k))=='Extrusion']
            records=[(at,v,n)for a,at,v,n,t in generic(b,tag,c)if p+24<a<q and t=='D']
            if len(records)!=1:
                C['wrongParameterCount']+=1
                continue
            (endName,value,name),=records
            values=[]
            zero=b[value:value+4]==bytes(4)
            for shift in (-4,-2,0,2,4,6,8,10):
                a=value+shift
                if endName<=a and a+8<=q:
                    x=struct.unpack_from('<d',b,a)[0]
                    if math.isfinite(x)and 1e-9<=x<=1000:
                        values.append([shift,a,x])
            rows.append(dict(file=d,stream=i,code=c,owner=owner,normal=r[9],origin=r[8],plane=r[7],
                             dirAt=p+10,reverse=reverse,nameLength=len(name),isD1=name=='D1',
                             valueAt=value,firstFourZero=zero,values=values))
    assert not W
    print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda r:(r['file'],r['stream']))),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
