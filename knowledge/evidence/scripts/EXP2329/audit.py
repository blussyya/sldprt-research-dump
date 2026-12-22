from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,D,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
H=sha256(R.read_bytes()).hexdigest()
P=S/'EXP2317/ledger.json'
prior=read(P)
base=prior['offsetNamespaces']
assert prior['through']==2317 and H==prior['rankSHA256']
assert base['extracted']==6620595 and base['resolvedFeatures']==3690674
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json')):
    for h,i,j,rs in read(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,b,*_ in read(S/f'EXP{n}/proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in read(R)['rows']
      if k=='Config-N-ResolvedFeatures'}
source={(q[0],q[1],q[4],q[5]):q for q in read(D/'original.json')['rows'] if q[16]}
out=defaultdict(list)
seen=defaultdict(set)
for h,i,a,b,f,t,l,r,lname,rname,digest in read(D/'proposal.json'):
    c,left,right,n=rank[h,i,l,r]
    q=source[h,i,l,r]
    assert 0<=l<=a<b<=r<=n and r-l==86 and c==q[2]==13000 and t=='outside'
    assert (left,right)==(lname,rname)==('copiedNamingLink.savedSecond','topologyReference.shortTag')
    assert q[7]==digest and len(digest)==64 and q[16] and not q[17]
    x=q[6]
    assert len(q[9])==1 and q[9]==q[10] and x==l+24
    assert f in ('topologyBox.literalCentreCopyXYZLE64','topologyBox.literalDiagonalCopyLE64')
    expected=(x,x+24) if f.endswith('CentreCopyXYZLE64') else (x+24,x+32)
    assert (a,b)==expected and f not in seen[h,i,l,r]
    seen[h,i,l,r].add(f)
    assert not any(a<y and m<b for m,y in used[h,i])
    used[h,i].append((a,b))
    out[h,i].append([a,b,f,2325,'plain'])
ordered=[[h,i,None,sorted(rows)] for (h,i),rows in sorted(out.items())]
count=sum(b-a for _,_,_,rows in ordered for a,b,*_ in rows)
assert set(seen)==set(source) and all(len(v)==2 for v in seen.values()) and len(ordered)==2 and count==64
totals={**base,'extracted':base['extracted']-count,'resolvedFeatures':base['resolvedFeatures']-count}
print(json.dumps(dict(through=2329,offsetNamespaces=totals,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(P.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
