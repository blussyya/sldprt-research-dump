"""Find the named D1 scalar of the next extrusion for cap comparisons."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,458)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from named_scalars import generic

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
F=struct.Struct('<d')


def main(root,maps,proof,out):
    W=defaultdict(list)
    for r in json.loads(proof.read_text())['rows']:
        if r['next'][1]=='Extrusion':
            W[r['file'],r['stream']].append(r)
    got=[]
    C=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        doc=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        if not doc:
            continue
        known={(int(r.get('id')),r.get('Name'))for r in xml(doc)if r.get('id')and r.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            W0=W.pop((h,i),())
            if not W0:continue
            try:
                tag=features_tag(b)
                nodes=[(a,z,j)for a,z,j,n in candidates(b,tag)if (j,n)in known]
                dims=[(a,z,v)for a,z,v,n,_ in generic(b,tag,c)if n=='D1']
            except BAD:
                continue
            for r in W0:
                C['target']+=1
                cand=[(j,nodes[k+1][0] if k+1<len(nodes) else len(b),z)
                      for k,(a,z,j)in enumerate(nodes) if j==r['next'][0] and a==r['end']]
                if len(cand)!=1:
                    continue
                _,z,q=cand[0]
                C['nextTyped']+=1
                xx=[v for a,z0,v in dims if q<=a<z and abs(F.unpack_from(b,v)[0])>1e-9
                    and abs(F.unpack_from(b,v)[0])<=100]
                C['hasD1']+=bool(xx)
                C['uniqueD1']+=len(xx)==1
                if len(xx)!=1:
                    continue
                got.append(dict(file=h,stream=i,code=c,at=r['at'],left=r['left'],end=r['end'],
                                owner=r['owner'],next=r['next'],D1=xx[0]))
    assert not W
    out.write_text(json.dumps(dict(totals=C,rows=sorted(got,key=lambda x:(x['file'],x['stream'],x['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(C)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
