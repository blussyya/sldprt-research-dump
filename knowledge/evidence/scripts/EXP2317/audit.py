from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,D,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=S/'EXP2297/ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2297 and H==prior['rankSHA256']
assert base['extracted']==6620839 and base['resolvedFeatures']==3690918
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json')):
    for h,i,j,rs in read(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in read(S/f'EXP{n}/proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
      if k=='Config-N-ResolvedFeatures'}
source={(q['h'],q['i'],q['start'],q['end']):q for q in read(D/'original.json')['rows']}
out=defaultdict(list)
for h,i,a,b,f,t,l,r,lname,rname,digest in read(D/'proposal.json'):
    c,left,right,n=rank[h,i,l,r]
    q=source.pop((h,i,l,r))
    assert 0<=l<=a<b==a+4<=r<=n and a in (r-400,r-404) and t=='outside'
    assert (left,right)==(lname,rname)==('referenceDisplay.emptyCString','parameterLeadIn.prefixWordsUnknown')
    assert q['streamSHA256']==digest and c==q['c']==q['release']==7000 and q['x']==a
    assert f=='referenceDisplayLegacyBlock.savedReleaseLE32'
    assert not any(a<y and x<b for x,y in used[h,i])
    used[h,i].append((a,b))
    out[h,i].append([a,b,f,2314,'plain'])
ordered=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(out.items())]
count=sum(b-a for _,_,_,rows in ordered for a,b,*_ in rows)
assert not source and count==244 and len(ordered)==2 and len({o[0] for o in ordered})==1
totals={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2317,offsetNamespaces=totals,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
