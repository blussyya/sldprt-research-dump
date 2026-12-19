"""Read named distance-and-angle values from primary modifier feature spans."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203,458)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from named_scalars import generic

CLASSES=('Chamfer_c','Fillet_c','moHoleWzd_c')
L={k:struct.pack('<HHH',65535,1,len(k))+k.encode()for k in CLASSES}


def main(root,maps,source):
    W={r['file']:r for r in json.loads(source.read_text()) if r['assembled'].get('unique',0)>r['stock']['unique']}
    counts=Counter()
    rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h not in W:
            continue
        r=W.pop(h)
        K=next(s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB'))
        names={(int(x.get('id')),x.get('Name')):x.tag for x in xml(K)if x.get('id')and x.get('Name')}
        s=next(q for q in f['streams']if q['id']==r['stream'])
        b=s['data'];tag=features_tag(b)
        raw=list(candidates(b,tag))
        index=[(a,z,j,n)for a,z,j,n in raw if (j,n)in names]
        for owner in r['assembled']['owners']:
            a,end,_,name=next(e for e in index if e[2]==owner)
            stop=min((p for p,*_ in raw if p>a),default=len(b))
            typed=[k for k,v in L.items() if b[a-len(v):a]==v]
            literal=typed[0]if len(typed)==1 else None
            kind=names[owner,name]
            counts['indexed:'+kind]+=1
            counts['literal:'+str(literal)]+=1
            if kind!='Feature' or literal not in ('Chamfer_c',None):
                continue
            short=struct.unpack_from('<H',b,a-2)[0]
            anchor=b.find(L['Chamfer_c'],0,a)
            if literal is None and not(0x8000<=short<0xffff and anchor>=0):
                counts['unbound']+=1
                continue
            dims=[]
            for p,q,v,n,k in generic(b,tag,c):
                if not a<p<stop or k!='D':
                    continue
                found=[]
                for shift in (-4,-2,0,2,4,6,8,10):
                    at=v+shift
                    if q<=at and at+8<=stop:
                        x=struct.unpack_from('<d',b,at)[0]
                        if math.isfinite(x)and 1e-12<=abs(x)<=1000:
                            found.append([shift,x])
                dims.append([p,q,v,n,found])
            rows.append(dict(file=h,stream=s['id'],code=c,owner=owner,typed=literal,range=[a,stop],
                             nameNodeEnd=end,type=kind,short=short,dims=dims))
    assert not W and sum(n for k,n in counts.items()if k.startswith('indexed:'))==27
    print(json.dumps(sorted(rows,key=lambda r:(r['file'],r['stream'])),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
