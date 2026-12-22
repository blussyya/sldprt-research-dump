from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,D,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=Path(sys.argv[4]) if len(sys.argv)>4 else S/'EXP2361/ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2361 and H==prior['rankSHA256']
assert base['extracted']==6620235 and base['resolvedFeatures']==3690314
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json'),(2351,'extractedDelta','ledger.json')):
    for h,i,j,rs in read(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in read(S/f'EXP{n}/proposal.json'):
        used[h,i].append((a,b))
prior_2355=read(Path(sys.argv[5]) if len(sys.argv)>5 else S/'EXP2355/ledger.json')
assert prior_2355['through']==2355
for h,i,j,rs in prior_2355['extractedDelta']+prior['extractedDelta']:
    assert j is None
    used[h,i].extend((a,b) for a,b,*_ in rs)
rank={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
      if k=='Config-N-ResolvedFeatures'}
O=read(D/'original.json')
proposal=read(D/'proposal.json')
source={(q[0],q[1],q[4],q[5]):q for q in O['rows']}
assert O['counts']['guarded']==42 and O['counts']['older']==8
out=defaultdict(list)
for h,i,a,b,f,t,l,r,lname,rname,digest in proposal:
    c,left,right,n=rank[h,i,l,r]
    q=source.pop((h,i,l,r))
    assert 0<=l<=a<b==a+4<=r<=n and c==q[2] and 0<q[7]<=c and t=='outside'
    assert (left,right)==(lname,rname)==('feature.tail','parameterLeadIn.prefixWordsUnknown')
    assert q[8]==digest and len(digest)==64 and q[6]==a
    assert not any(any(row) for row in q[12]) and q[13] and not q[14] and not q[15]
    assert f=='featureTailLegacyBlock.savedReleaseLE32'
    assert not any(a<y and m<b for m,y in used[h,i])
    used[h,i].append((a,b))
    out[h,i].append([a,b,f,2360,'plain'])
ordered=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(out.items())]
count=sum(b-a for _,_,_,rows in ordered for a,b,*_ in rows)
assert not source and len(proposal)==42 and count==168
totals={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2363,offsetNamespaces=totals,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
