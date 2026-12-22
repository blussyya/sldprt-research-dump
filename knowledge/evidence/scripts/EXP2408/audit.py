from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

S,E,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
P=S/'EXP2402/ledger.json'
A=read(P)
base=A['offsetNamespaces']
D=sha256(R.read_bytes()).hexdigest()
assert A['through']==2402 and A['rankSHA256']==D
used=defaultdict(list)
for n,f,k in ((2181,'delta-and-ledger','delta'),
              *((e,'ledger','extractedDelta') for e in
                (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402))):
    for h,i,j,rr in read(S/f'EXP{n}'/(f+'.json'))[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,b,*_ in read(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,b))
l,r='copiedNamingLink.savedSecond','topologyComponent.innerTag'
rank={(h,i,a,b):(c,z) for h,i,c,a,b,l0,r0,z,k in read(R)['rows']
      if (l0,r0,k)==(l,r,'Config-N-ResolvedFeatures')}
patch=defaultdict(list)
for mode in ('original','net'):
    proof=read(E/(mode+'.json'))
    assert proof['rankSHA256']==D
    independent=read(E/(mode+'-direct.json'))
    rows=proof['rows']
    assert {(q['h'],q['n'],q['rfSHA256']) for q in rows}=={tuple(t[:3]) for t in independent}
    assert len(rows)==proof['counts']['copied']
    assert len({(q['h'],q['i'],q['p']) for q in rows})==len(rows)
    for q in rows:
        h,i,c,a,z,p,w=[q[k] for k in ('h','i','c','a','z','p','w')]
        assert q['checkedShifts']==[4,4]
        assert {138:(28,43),184:(28,43),370:(218,83)}[z-a]==(p-a,w)
        if mode!='original':
            continue
        assert (h,i,a,z) in rank and rank[h,i,a,z][0]==c
        assert a<=p-2<p<p+w<=z<rank[h,i,a,z][1]
        assert not any(p-2<y and x<p+w for x,y in used[h,i])
        used[h,i].append((p-2,p+w))
        patch[h,i].extend([[p-2,p,'pairedTopologyComponent.innerTagCopyLE16',2408,'plain'],
                           [p,p+w,'pairedTopologyComponent.completeBodyCopy',2408,'plain']])
    print(mode,Counter((q['c'],q['z']-q['a']) for q in rows),file=sys.stderr)
rows=[[h,i,None,sorted(r)] for (h,i),r in sorted(patch.items())]
count=sum(b-a for _,_,_,r in rows for a,b,*_ in r)
assert count==620
after={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2408,offsetNamespaces=after,extractedDelta=rows,rankSHA256=D,
                      priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
