"""Compare sketch line flags with finite native side evidence."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{k}') for k in (183,192,203,213)]
from arrays import arrays, inputs, u32
from chains import CHAIN, closed, entities, records
from feature_nodes import candidates, features_tag, xml
from virtual import recover


def packed(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def main(root,maps,source,support,finite,native):
    wanted=defaultdict(list)
    for r in json.loads(source.read_text())['rows']:
        if r['owner']==139 and r['primary'] and all(q[2]=='line' for q in r['primary']):
            wanted[r['file'],r['stream']].append(r)
    S={(r['stream'],r['at']):r for r in packed(support)}
    F={(r['stream'],r['at']):r for r in packed(finite)}
    N={(r['stream'],r['at']):r for r in packed(native)['rows']}
    older = packed(B/'EXP1103'/'checked-side-supports.json.xz')
    older = [r for r in older if len(r['primary'])==1 and r['primary'][0][0]=='line' and r['p']['faces']]
    olderFin = packed(B/'EXP1108'/'checked-fin-spans.json.xz')
    took={(r['file'],r['stream'],r['at'])for r in olderFin if r['primary']['faces']}
    controls=defaultdict(list)
    for r in older:
        controls[r['file'],r['stream']].append(r)
    chains,rows,totals=[],[],Counter()
    for f in inputs(root,maps):
        h=f['sha']
        for s in f['streams']:
            key=h,s['id']
            if key not in wanted and key not in controls:
                continue
            b=s['data'];code=f['version']
            regular=list(arrays(b,code))
            extra,_=recover(b,code,regular)
            all_arrays=regular+[q[0]for q in extra]
            flags={o[1]:u32(b,o[4]) for g in all_arrays for o in g[3]}
            if key in controls:
                for r in controls.pop(key):
                    value=flags[r['primary'][0][1]]
                    totals['earlierSupport']+=1
                    totals['earlierSetLowBit']+=value&1
                    if (h,s['id'],r['at']) in took:
                        totals['earlierFinite']+=1
                        totals['earlierFiniteSetLowBit']+=value&1
            if key not in wanted:
                continue
            W=wanted.pop(key)
            kw=next(q for q in f['streams']if q['type']in ('KeyWords','KeyWords__ZLB'))
            names={(int(x.get('id')),x.get('Name')) for x in xml(kw)
                   if x.get('id') and x.get('Name')}
            features=[(a,j) for a,_,j,n in candidates(b,features_tag(b)) if (j,n)in names]
            a,=[p for p,i in features if i==127]
            t,=[p for p,i in features if i==139]
            end=min(p for p,_ in features if p>t)
            g,=[q for q in all_arrays if a<q[0]<q[1]<t]
            by_p,_=entities(b,g)
            admitted=[]
            for _,stop,_,kind,choices in records(b[:end],b.index(CHAIN)):
                for p,q,tag,ids in choices:
                    if g[1]<p<stop and kind==6 and closed(ids,by_p) is True:
                        admitted.append((p,stop,ids))
            p,q,ids=next(iter(admitted))
            assert len(admitted)==1 and len(ids)==8
            chains.append(dict(stream=s['id'],at=p,end=q,keys=ids,child=127))
            for r in W:
                k=r['stream'],r['at']
                values=[[q[3],flags[q[3]]] for q in r['primary']]
                line=r['keys'][0]
                match=bool(N[k]['matchedStates'])
                finiteBySource={x['at']:bool(x['faces'])for x in F[k]['primaryBySource']}
                if not match:
                    assert line not in ids and len(values)==1 and values[0][1]==5
                    totals['missingWithLowBit']+=1
                elif len(values)==2:
                    assert sorted(x[1]for x in values)==[4,5] and all(finiteBySource[a]for a,_ in values)
                    totals['coincidentLowBitPair']+=1
                else:
                    assert match and len(values)==1 and values[0][1]==4 and bool(S[k]['p']['faces'])
                    totals['singleBoundaryLine']+=1
                rows.append(dict(stream=s['id'],at=r['at'],key=line,flags=values,exactName=match,
                                 inCheckedChain=line in ids,finiteBySource=finiteBySource))
    assert not wanted and not controls
    assert totals['missingWithLowBit']==184 and totals['coincidentLowBitPair']==44
    assert totals['earlierSetLowBit']==totals['earlierFiniteSetLowBit']==0
    print(json.dumps(dict(totals=totals,chains=chains,rows=rows),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
