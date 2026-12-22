from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,D,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=S/'EXP2345/ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2345 and H==prior['rankSHA256']
assert base['extracted']==6620483 and base['resolvedFeatures']==3690562
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json')):
    for h,i,j,rs in read(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in read(S/f'EXP{n}/proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
      if k=='Config-N-ResolvedFeatures'}
origin=read(D/'original.json')
proposal=read(D/'proposal.json')
assert proposal==origin['proposal']
source={(q['h'],q['i'],q['a'],q['z']):q for q in origin['rows']}
out=defaultdict(list)
for h,i,a,b,f,t,l,r,lname,rname,digest in proposal:
    c,left,right,n=rank[h,i,l,r]
    q=source.pop((h,i,l,r))
    assert 0<=l<=a<b==a+8<=r<=n and r-l==135 and c==q['c']==9000 and t=='outside'
    assert (left,right)==(lname,rname)==('feature.tail','feature.name')
    assert q['digest']==digest and len(digest)==64 and q['clockAt']==a
    assert q['keywordLeft'] and q['keywordRight'] and q['exactSecondNodeHits']==[q['leftNode']]
    assert q['rawNodeHits']==[q['leftNode'][0]] and q['rightNode'][0]==r
    assert not q['followingSecond'] and not q['flippedSecond'] and not any(q['shiftedClock'])
    assert f=='profilePrelude.exactPriorNamedFiletimeCopy'
    assert not any(a<y and m<b for m,y in used[h,i])
    used[h,i].append((a,b))
    out[h,i].append([a,b,f,2346,'plain'])
ordered=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(out.items())]
count=sum(b-a for _,_,_,rows in ordered for a,b,*_ in rows)
assert not source and len(proposal)==14 and len({h for h,i,_,_ in ordered})==3 and count==112
totals={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2351,offsetNamespaces=totals,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
