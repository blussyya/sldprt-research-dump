from collections import defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

S,E,R=map(Path,sys.argv[1:4])
P=(Path(sys.argv[4]) if len(sys.argv)>4 else S/'EXP2392')/'ledger.json'
read=lambda p:json.loads(p.read_bytes())
rank_sha=sha256(R.read_bytes()).hexdigest()
prior=read(P)
B=prior['offsetNamespaces']
assert prior['through']==2392 and prior['rankSHA256']==rank_sha
assert B['extracted']==6618195 and B['resolvedFeatures']==3689922
ledger1=read(S/'EXP2371/ledger.json')
assert ledger1['through']==2371 and sha256((S/'EXP2371/ledger.json').read_bytes()).hexdigest()==prior['priorLedgerSHA256']
used=defaultdict(list)
extra=defaultdict(list)
for i in (2286,2294):
    for h,j,a,z,*_ in read(S/f'EXP{i}/proposal.json'):
        extra[h,j].append((a,z))
for w in (ledger1,prior):
    for h,j,k,rows in w['extractedDelta']:
        assert k is None and all(not any(a<e and o<b for o,e in extra[h,j]) for a,b,*_ in rows)
for n,key,name in ((2181,'delta','delta-and-ledger.json'),
                   *((n,'extractedDelta','ledger.json') for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371))):
    for h,i,j,rr in read(S/f'EXP{n}'/name)[key]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rr)
for h,i,j,rr in prior['extractedDelta']:
    assert j is None
    used[h,i].extend((a,b) for a,b,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,b,*_ in read(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,b):(c,l,r,n) for h,i,c,a,b,l,r,n,k in read(R)['rows'] if k=='Config-N-ResolvedFeatures'}
O=read(E/'original.json')
N=json.loads(lzma.open(E/'net.json.xz').read())
def eligible(row):
    h,i,c,a,b,ends,alternatives,matching,old,copies,digest=row
    return b-a==66 and len(alternatives)==1 and alternatives==matching and alternatives[0]==[a+34,a+42,b-12,'short',1]
same=[x for x in N['rows'] if eligible(x)]
assert len(same)==49 and len({q[0] for q in same})==38 and len({(q[0],q[1],q[6][0][0]) for q in same})==49
assert not O['counts']['shiftedCountMatches'] and not N['counts']['shiftedCountMatches']
scope={(q[0],q[1],q[3],q[4]):q for q in O['rows'] if eligible(q)}
assert len(scope)==3 and len({q[0] for q in scope.values()})==2
rows=defaultdict(list)
for h,i,a,b,f,t,l,r,sha in read(E/'proposal.json'):
    key=h,i,l,r
    q=scope.pop(key)
    c,x,y,z=rank[key]
    assert c==q[2] and c in (15000,18000) and l<=a<b==a+4<=r<=z
    assert (x,y)==('copiedNamingLink.savedSecond','topologyReference.shortTag')
    assert f=='topologyPreReferenceList.elementCountLE32' and t=='outside' and len(sha)==64 and sha==q[-1]
    assert a==q[6][0][0] and q[5]==[[q[6][0][2],'short']] and not q[8] and not q[9]
    assert not any(a<d and c1<b for c1,d in used[h,i])
    used[h,i].append((a,b))
    rows[h,i].append([a,b,f,2393,'plain'])
assert not scope and len(rows)==3
proposals=[[h,i,None,sorted(z)] for (h,i),z in sorted(rows.items())]
count=sum(b-a for _,_,_,z in proposals for a,b,*_ in z)
assert count==12
after={**B,'extracted':B['extracted']-count,'resolvedFeatures':B['resolvedFeatures']-count}
print(json.dumps(dict(through=2395,offsetNamespaces=after,extractedDelta=proposals,rankSHA256=rank_sha,
                      priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
