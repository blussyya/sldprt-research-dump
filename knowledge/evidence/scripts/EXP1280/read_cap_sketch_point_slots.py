"""Locate the preceding indexed sketch's counted endpoint arrays."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,192,203)]
from arrays import arrays,inputs
from feature_nodes import candidates,features_tag,xml
from virtual import recover

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
H=struct.Struct('<2H')


def run(root,maps,previous,caps,out):
    T={(r['file'],r['stream'],r['at']):r for r in json.loads(caps.read_text())['rows'] if r['pairs']}
    W=defaultdict(list)
    for r in json.loads(previous.read_text())['rows']:
        if (r['file'][:8],r['stream'],r['at'])in T:
            W[r['file'],r['stream']].append(r)
    outRows=[]
    C=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            Q=W.pop((h,i),())
            if not Q:
                continue
            K=next((v for v in f['streams']if v['type']in ('KeyWords','KeyWords__ZLB')),None)
            try:
                ids={(int(v.get('id')),v.get('Name')) for v in xml(K) if v.get('id')and v.get('Name')}
                nodes=[(a,z,j)for a,z,j,n in candidates(b,features_tag(b))if (j,n)in ids]
                primary=list(arrays(b,c))
                extra,_=recover(b,c,primary)
                V=sorted(primary+[x[0] for x in extra],key=lambda r:r[0])
            except BAD:
                continue
            for r in Q:
                C['pairedCaps']+=1
                z=r['end'];k=[j for j,(a,q,_)in enumerate(nodes)if a==z]
                if len(k)!=1 or k[0]==0:
                    continue
                a,q,j=nodes[k[0]-1]
                if j!=r['owner'][0]:
                    continue
                X=[x for x in V if q<=x[0]<r['at'] and x[1]<=r['at']]
                if len(X)!=1:
                    C['noUniqueArray']+=1
                    continue
                x=X[0]; ps=x[2]
                endpoints={u for L in x[3:5] for e in L for u in H.unpack_from(b,e[3])}
                if not endpoints or max(endpoints)>=len(ps):
                    continue
                pts=sorted(ps[i][3]+2 for i in endpoints)
                C['foundArray']+=1
                C['namedEndpointSlots']+=len(pts)
                outRows.append(dict(file=h,stream=i,code=c,at=r['at'],left=r['left'],end=z,owner=r['owner'],
                                    next=r['next'],D1=r['D1'],sketchArray=x[0],pointOffsets=pts))
    assert not W
    out.write_text(json.dumps(dict(totals=C,rows=sorted(outRows,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(C)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
