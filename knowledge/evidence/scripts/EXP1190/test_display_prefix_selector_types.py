"""Compare repeated display-prefix words with independently indexed dimensions."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,195)]
from arrays import inputs
from parameters import CONFIG, NUMBER, candidates, database, features_tag, headers, keyword, short

D=struct.Struct('<d')
BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)


def main(root,maps,prefixes):
    K=defaultdict(list)
    for a in json.loads(prefixes.read_text())['rows']:
        if a[8] or 63 in a[10]:
            K[a[0],a[1]].append(a)
    C=Counter(); roles=defaultdict(Counter); copy_roles=Counter()
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version']
        if not any(key[0]==h for key in K):
            continue
        ss={s['type']:s for s in f['streams']}
        k=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        if k is None:
            continue
        keys,words=keyword(k)
        values=defaultdict(set)
        try:
            active,=[r[4]for r in headers(ss['CMgrHdr2']['data'],c)[0]if r[3]]
            if s:=ss.get('PMISemanticDataDB'):
                for x in database(s,Counter())[0].values():
                    if b'cadText' not in x or len(x[b'dimItems'])!=1:
                        continue
                    v=x[b'dimItems'][0]
                    if b'value' in v and b'dimSubType'in v:
                        values[x[b'cadText'].decode()].add((v[b'dimSubType'].decode(),v[b'value']))
        except BAD:
            active=None
            values.clear()
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (batch:=K.pop((h,i),None)):
                continue
            tag=features_tag(b)
            F=sorted((p,owner,n)for p,_,owner,n in candidates(b,tag)if (owner,n)in keys)
            starts=[q[0]for q in F]
            scalar={a:(p,n)for p,_,a,n in short(b,tag,c)}
            cfg=CONFIG.fullmatch(s['name'])
            live=cfg is not None and int(cfg[1])==active
            for a0 in batch:
                a,z,selector=a0[3],a0[4],a0[7]
                C['records']+=1
                C['active']+=live
                p,n=scalar[a]
                j=bisect_left(starts,p)-1
                if j<0:
                    continue
                label=n+'@'+F[j][2]
                v=D.unpack_from(b,a)[0]
                if not math.isfinite(v)or not 1e-8<=abs(v)<=1000 or v in (-1,1):
                    continue
                kind={text for text,x in values.get(label,()) if live and x==v and text}
                W=set()
                for token in words.get(label,()):
                    mark,r,degree=NUMBER.fullmatch(token).groups()
                    r=r.replace(',','.')
                    precision=len(r.partition('.')[2])
                    scales=[math.pi/180] if degree else [.001,.0254,.01,1]
                    if any(abs(float(r)*x-v)<=x*(.5*10**(-precision)+1e-10) for x in scales):
                        W.add('angle' if degree else 'radius' if mark=='R'else 'diameter' if mark else 'unmarked')
                if a0[8]:
                    C['acceptedWithNontrivialValue']+=1
                    s0=roles[str(selector)]
                    s0['rows']+=1
                    if len(kind)==1:s0['PMI:'+next(iter(kind))]+=1
                    if len(W)==1:s0['Keywords:'+next(iter(W))]+=1
                if 63 in a0[10]:
                    copy_roles['rows']+=1
                    if len(kind)==1:copy_roles['PMI:'+next(iter(kind))]+=1
                    if len(W)==1:copy_roles['Keywords:'+next(iter(W))]+=1
    C['skipped']+=sum(map(len,K.values()))
    print(json.dumps(dict(counts=C,selectorTypes=roles,copiedScalarTypes=copy_roles),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
