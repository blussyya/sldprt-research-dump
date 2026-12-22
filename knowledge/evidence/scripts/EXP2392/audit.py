from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S, E, R = map(Path, sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=(Path(sys.argv[4]) if len(sys.argv)>4 else S/'EXP2371')/'ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2371 and H==prior['rankSHA256']
assert base['extracted']==6618419 and base['resolvedFeatures']==3690146
used=defaultdict(list)
for n,name,file in (
    (2181,'delta','delta-and-ledger.json'),
    *((n,'extractedDelta','ledger.json') for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363)),
):
    for h,i,j,rr in read(S/f'EXP{n}'/file)[name]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rr)
for h,i,j,rr in prior['extractedDelta']:
    assert j is None
    used[h,i].extend((a,b) for a,b,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in read(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,b):(c,l,r,n) for h,i,c,a,b,l,r,n,k in read(R)['rows'] if k=='Config-N-ResolvedFeatures'}
o=read(E/'original.json')
N=read(E/'net.json')
P0=read(E/'proposal.json')
assert o['counts']['uniqueBoth']==28 and o['counts']['exactIndividual']==56
assert N['counts']['uniqueBoth']==179 and N['counts']['exactIndividual']==358
assert not o['counts']['anyPhaseCollision'] and not N['counts']['anyPhaseCollision']
assert o['proposal']==P0
scope={(x['h'],x['i'],x['a'],x['z']):x for x in o['rows'] if len(x['eligiblePairs'])==1}
counts=Counter(q['c'] for q in scope.values())
assert counts=={8000:2,9000:26}
patch=defaultdict(list)
selected=defaultdict(set)
for h,i,a,b,f,k,l,r,n0,n1,H0 in P0:
    key=h,i,l,r
    q=scope[key]
    c,l0,r0,end=rank[key]
    assert q['c']==c and q['cfg']>=0 and q['release']<=c
    assert (l0,r0)==(n0,n1)==('checkedCopiedName.nativeWord7','parameterRelease.savedRelease')
    assert k=='outside' and f=='pairedReleaseList.elementCountLE32'
    assert q['rfDigest']==H0 and len(H0)==64 and min(q['stored'])>0
    assert l<=a<b==a+4<=r<=end and a in (q['p']+10,q['q']+10)
    assert [q['stored']]==q['eligiblePairs'] and q['inferredLengths']==[[v] for v in q['stored']]
    assert not any(z for row in q['shifted'] for z in row)
    assert not any(a<y and m<b for m,y in used[h,i])
    used[h,i].append((a,b))
    selected[key].add(a)
    patch[h,i].append([a,b,f,2388,'plain'])
assert len(selected)==28 and set(selected)==set(scope)
assert all(v=={scope[k]['p']+10,scope[k]['q']+10} for k,v in selected.items())
rows=[[h,i,None,sorted(r)] for (h,i),r in sorted(patch.items())]
assert len({q[0] for q in rows})==3
count=sum(b-a for _,_,_,r in rows for a,b,*_ in r)
assert count==224
after={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2392,offsetNamespaces=after,extractedDelta=rows,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
