from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,D,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=Path(sys.argv[4]) if len(sys.argv)>4 else S/'EXP2355/ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2355 and H==prior['rankSHA256']
assert base['extracted']==6620323 and base['resolvedFeatures']==3690402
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
for h,i,j,rs in prior['extractedDelta']:
    assert j is None
    used[h,i].extend((a,b) for a,b,*_ in rs)
rank={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
      if k=='Config-N-ResolvedFeatures'}
origin=read(D/'original.json')
proposal=read(D/'proposal.json')
assert proposal==origin['proposal'] and origin['counts']['strictPositive']==11
source={(q['h'],q['i'],q['at']):q for q in origin['rows'] if not q['reason']}
out=defaultdict(list)
seen=defaultdict(set)
for h,i,a,b,f,t,l,r,lname,rname,digest in proposal:
    c,left,right,n=rank[h,i,l,r]
    offset=a if f.endswith('FeatureIdLE32') else a-4
    q=source[h,i,offset]
    assert 0<=l<=a<b==a+4<=r<=n and c==q['c'] in (11000,15000) and t=='outside'
    assert (left,right)==(lname,rname) and q['flanks']==[[l,r,lname,rname]]
    assert q['digest']==digest and len(digest)==64 and q['right']==[r]
    assert len(q['source'])==1 and q['source'][0][-1]==['Plane'] and not any(q['shift'])
    offsets={'shortPlanePrelude.referencedPlaneFeatureIdLE32':q['at'],
             'shortPlanePrelude.referencedPlaneSavedSecondLE32':q['at']+4}
    assert a==offsets[f] and f not in seen[h,i,offset]
    seen[h,i,offset].add(f)
    assert not any(a<y and m<b for m,y in used[h,i])
    used[h,i].append((a,b))
    out[h,i].append([a,b,f,2358,'plain'])
ordered=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(out.items())]
count=sum(b-a for _,_,_,rows in ordered for a,b,*_ in rows)
assert set(seen)==set(source) and all(len(x)==2 for x in seen.values())
assert len(proposal)==22 and len({h for h,i,_,_ in ordered})==4 and count==88
totals={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2361,offsetNamespaces=totals,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
