from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,D,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=S/'EXP2329/ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2329 and H==prior['rankSHA256']
assert base['extracted']==6620531 and base['resolvedFeatures']==3690610
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json')):
    for h,i,j,rs in read(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in read(S/f'EXP{n}/proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
      if k=='Config-N-ResolvedFeatures'}
source={(r['h'],r['i'],r['a'],r['z']):r for r in read(D/'original.json')}
out=defaultdict(list)
seen=defaultdict(set)
for h,i,a,b,f,t,l,r,lname,rname,digest in read(D/'proposal.json'):
    c,left,right,n=rank[h,i,l,r]
    q=source[h,i,l,r]
    assert 0<=l<=a<b==a+4<=r<=n and r-l in (321,325) and c==q['code'] and t=='outside'
    assert (left,right)==(lname,rname)==('copiedNamingLink.savedSecond','parameterRelease.savedRelease')
    own=q['own'];p=q['p']
    assert q['digest']==digest and len(digest)==64 and p==r-303
    assert own['namedAtom'] and not own['indexOnly'] and not any(own['shift']) and all(x[-1]==1 for x in own['hits'])
    assert q['adjacent']=='zero'
    fs={'pairedBackup.nativeBodyAtomLE32':p+11,'pairedBackup.repeatedNativeBodyAtomLE32':p+123}
    assert fs[f]==a and f not in seen[h,i,l,r]
    seen[h,i,l,r].add(f)
    assert not any(a<y and m<b for m,y in used[h,i])
    used[h,i].append((a,b))
    out[h,i].append([a,b,f,2342,'plain'])
ordered=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(out.items())]
count=sum(b-a for _,_,_,rows in ordered for a,b,*_ in rows)
assert len(seen)==6 and all(len(v)==2 for v in seen.values()) and len({h for h,i,a,b in seen})==2 and count==48
totals={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2345,offsetNamespaces=totals,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
