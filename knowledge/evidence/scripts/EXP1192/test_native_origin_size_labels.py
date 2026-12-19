"""Check indexed radius and diameter labels for matching native circle centers."""
from bisect import bisect_left
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}')for x in (183,195)]
from arrays import inputs
from parameters import CONFIG, NUMBER, candidates, database, features_tag, headers, keyword, short

BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
D=struct.Struct('<d')


def main(root,maps,origins):
    W=defaultdict(list)
    for r in json.loads(origins.read_text())['hits']:
        if r[-1][0]:
            W[r[0],r[1]].append(r)
    C=Counter(); out=[]
    for f in inputs(root,maps):
        h=f['sha'][:8];code=f['version']
        if not any(k[0]==h for k in W):
            continue
        S={s['type']:s for s in f['streams']}
        K=S.get('KeyWords',S.get('KeyWords__ZLB'))
        names,words=keyword(K)
        active=None;values=defaultdict(set)
        try:
            active,=[r[4]for r in headers(S['CMgrHdr2']['data'],code)[0]if r[3]]
            if s:=S.get('PMISemanticDataDB'):
                for x in database(s,Counter())[0].values():
                    if b'cadText' not in x or len(x[b'dimItems'])!=1:
                        continue
                    v=x[b'dimItems'][0]
                    if b'value'in v and b'dimSubType'in v:
                        values[x[b'cadText'].decode()].add((v[b'dimSubType'].decode(),v[b'value']))
        except BAD:
            active=None
            values.clear()
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (Q:=W.pop((h,i),None)):
                continue
            tag=features_tag(b)
            F=sorted((p,k,n)for p,_,k,n in candidates(b,tag)if (k,n)in names)
            P=[x[0]for x in F]
            scalars={p:(a,n)for a,_,p,n in short(b,tag,code)}
            cfg=CONFIG.fullmatch(s['name'])
            active_scope=cfg is not None and int(cfg[1])==active
            for r in Q:
                a,z=r[3:5]
                o,ls=r[-1][0]
                namestart,name=scalars[a]
                j=bisect_left(P,namestart)-1
                if j<0:continue
                k=name+'@'+F[j][2]
                value=D.unpack_from(b,a)[0]
                if not math.isfinite(value)or abs(value)<1e-8:continue
                C['finiteTypedCandidate']+=1
                types=set()
                for label,v in values.get(k,()):
                    if not active_scope or value!=v:continue
                    if label=='Radial':types.add(('radius','PMI'))
                    if label=='Diameter':types.add(('diameter','PMI'))
                for raw in words.get(k,()):
                    mark,n,degree=NUMBER.fullmatch(raw).groups()
                    if mark not in ('R','<MOD-DIAM>')or degree:continue
                    x=n.replace(',','.')
                    digits=len(x.partition('.')[2])
                    if any(abs(float(x)*scale-value)<=scale*(.5*10**(-digits)+1e-10)
                           for scale in (.001,.0254,.01,1.)):
                        types.add(('radius'if mark=='R'else'diameter','Keywords'))
                if not types:continue
                if len({x[0]for x in types})!=1:
                    C['ambiguousSizeKind']+=1
                    continue
                kind=next(iter(types))[0]
                C['typed'+kind.title()]+=1
                j=3 if kind=='radius'else 4
                tested=[x[0]for x in ls if x[j]]
                column=[x[0]for x in ls if x[j] and x[5]]
                row=[x[0]for x in ls if x[j] and x[6]]
                alternative=[i for i,v in enumerate(r[-1]) if v and any(x[j]for x in v[1])]
                C['typedSizeAndThirdColumn']+=bool(column)
                C['typedSizeAndThirdRow']+=bool(row)
                C['typedSizeOnlyRotatedNegated']+=alternative==[0]
                C['typedSizeExact']+=bool(tested)
                C['typedSizeExact'+kind.title()]+=bool(tested)
                C['typedSizeExactPMI']+=bool(tested)and (kind,'PMI')in types
                out.append([h,i,code,a,z,kind,sorted(t for _,t in types),o,tested,column,row,alternative])
    assert not W
    print(json.dumps(dict(counts=C,rows=sorted(out)),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
