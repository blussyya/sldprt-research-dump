"""Compare checked attachment scalars with the separately labelled document dimensions."""
import json
import math
import re
import struct
import sys
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,195,458)]
from arrays import inputs
from parameters import CONFIG,NUMBER,candidates,database,features_tag,headers,keyword
from named_scalars import generic

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)


def run(root,maps,proof,out):
    W=defaultdict(list)
    for r in json.load(proof.open())['rows']:
        W[r['file'],r['stream']].append(r)
    C=defaultdict(Counter)
    by_file=defaultdict(set)
    for h,i in W:
        by_file[h].add(i)
    seen=set()
    rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        selected=by_file.get(h)
        if not selected:
            continue
        S={s['type']:s for s in f['streams']}
        try:
            K,L=keyword(S.get('KeyWords') or S['KeyWords__ZLB'])
            active,=[q[4]for q in headers(S['CMgrHdr2']['data'],3400 if c==3800 else c)[0] if q[3]]
        except BAD:
            for i in selected:
                C['all']['withoutDocumentIndex']+=len(W.pop((h,i)))
            continue
        pmi=S.get('PMISemanticDataDB')
        P=defaultdict(set)
        if pmi:
            try:
                for q in database(pmi,Counter())[0].values():
                    if b'cadText' in q and len(q[b'dimItems'])==1:
                        v=q[b'dimItems'][0]
                        P[q[b'cadText'].decode()].add((v[b'dimSubType'].decode(),v[b'value']))
            except BAD:
                pass
        for s in f['streams']:
            b,i=s['data'],s['id']
            Q=W.pop((h,i),[])
            if not Q:
                continue
            cfg=CONFIG.fullmatch(s['name'])
            t=features_tag(b)
            nodes=[(a,n)for a,z,j,n in candidates(b,t)if (j,n) in K]
            idx=[a for a,_ in nodes]
            dims=defaultdict(list)
            for at,end,value,n,typ in generic(b,t,c):
                k=bisect_right(idx,at)-1
                if k<0:continue
                for d in (0,4):
                    dims[value+d].append((n+'@'+nodes[k][1],typ))
            for r in Q:
                D=C[r['mode']]
                D['record']+=1
                scalar=r['left']-8
                v=abs(struct.unpack_from('<d',b,scalar)[0])
                keys=dims.get(scalar)
                if not keys or len(keys)!=1:
                    continue
                D['namedScalar']+=1
                key,kind=keys[0]
                names=set()
                for obs in L.get(key,()):
                    m=NUMBER.fullmatch(obs)
                    if m is None:continue
                    prefix,val,angle=m.groups()
                    val=val.replace(',','.')
                    bar=(.5*10**(-len(val.partition('.')[2]))+1e-10)
                    scales=(math.pi/180,) if angle else (.001,.0254,.01,1.)
                    if any(abs(v-abs(float(val))*q)<=bar*q for q in scales):
                        names.add('angle' if angle else 'radius'if prefix=='R' else 'diameter'if prefix else 'length')
                ptype=[]
                if cfg and int(cfg[1])==active:
                    ptype=sorted({typ for typ,y in P.get(key,()) if math.isfinite(y) and abs(v-abs(y))<1e-12})
                D['typedKeyword']+=len(names)==1
                D['activePMI']+=len(ptype)==1
                for label in names:
                    D['keyword.'+label]+=1
                for label in ptype:
                    D['PMI.'+label]+=1
                if names or ptype:
                    rows.append(dict(file=h,stream=i,code=c,at=r['at'],mode=r['mode'],keyword=sorted(names),pmi=ptype,
                                     sameScalarLength=r['matchesLength'],coplanar=r['coplanar']))
    assert not W
    out.write_text(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(C)
if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
