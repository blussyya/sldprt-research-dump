"""Fit the known face roles on one release and test the remaining witnesses."""
from collections import Counter, defaultdict
from itertools import product
import json
import sys


def want(table):
    return {(r[0],r[1],r[2],r[3]):r[4:6] for r in table}


def roles(row):
    long_at, order = row
    return tuple(('long' if j == long_at else 'short',x) for j,x in enumerate(order))


S=defaultdict(list)
J=want(json.load(open(sys.argv[1]))['rows'])
counts=Counter()
for r in json.load(open(sys.argv[2]))['stars']:
    key=tuple(r[:4])
    if key not in J:
        continue
    if r[4] == 'final':
        raise ValueError('unexpected current match')
    group=J[key]
    fids=r[-1]
    if len(fids)!=3 or any(z[2] is None for z in fids):
        counts['unresolvedAnalyticStar']+=1
        continue
    f=frozenset(z[2] for z in fids)
    if len(f)!=3:
        counts['notThreeDistinctFaces']+=1
        continue
    S[key].append((roles(group),f,r[10],r[8],r[5],fids))

training=[s[0] for k,s in S.items() if k[2]==9000 and s[0][2]==6]
assert len(training)>0 and all(len(v)==1 for v in S.values())
domains={}
for rs,F,*_ in training:
    for q in rs:
        domains[q]=domains.get(q,F)&F
key=sorted(domains)
fitted=[]
for values in product(*(sorted(domains[q]) for q in key)):
    m=dict(zip(key,values))
    if all(frozenset(m[r] for r in rs)==F for rs,F,*_ in training):
        fitted.append(m)
assert len(fitted)==1
m=fitted[0]
shift={**m,('short',1):m['short',3],('short',3):m['short',1]}
rows=[]
for (d,i,c,at),items in sorted(S.items()):
    rs,F,fc,vid,stage,faces=items[0]
    predicted=[m[r] for r in rs]
    hit=frozenset(predicted)==F
    alias=frozenset(m.get(('short',v),m.get(('long',v))) for _,v in rs)==F
    neg=frozenset(shift[r] for r in rs)==F
    train=c==9000 and fc==6
    counts[f'code{c}.faces{fc}.tested']+=1
    counts[f'code{c}.faces{fc}.match']+=hit
    counts['train' if train else 'holdout']+=1
    counts['trainMatch' if train else 'holdoutMatch']+=hit
    counts['dropRoleControl']+=alias
    counts['swapSideControl']+=neg
    rows.append([d,i,c,at,fc,stage,vid,rs,sorted(F),predicted,hit,alias,neg,
                 [(n,s,p,owner) for n,s,p,owner in faces]])
role_free_counts=Counter((tuple(v for _,v in r[7]),tuple(r[8])) for r in rows)
labels=sorted(set(m.values()))
counts['bestWordOnlyAssignment']=max(
    sum(n for (order,F),n in role_free_counts.items()
        if {values[v] for v in order}==set(F))
    for values in product(labels,repeat=4))
counts['distinctSourceFiles']=len({r[0] for r in rows})
counts['structuredTriads']=len(J)
counts['triadAndGeometry']=len(S)
print(json.dumps(dict(counts=counts,rules=[[*k,v] for k,v in sorted(m.items())],rows=rows),indent=2,sort_keys=True))
