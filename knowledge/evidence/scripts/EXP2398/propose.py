from collections import defaultdict
import json
from pathlib import Path
import sys

S,P=map(Path,sys.argv[1:])
load=lambda p:json.loads(p.read_text())
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),(2283,'extractedDelta','ledger.json'),
              (2289,'extractedDelta','ledger.json'),(2297,'extractedDelta','ledger.json'),
              (2317,'extractedDelta','ledger.json'),(2329,'extractedDelta','ledger.json'),
              (2345,'extractedDelta','ledger.json'),(2351,'extractedDelta','ledger.json'),
              (2355,'extractedDelta','ledger.json'),(2361,'extractedDelta','ledger.json'),
              (2363,'extractedDelta','ledger.json'),(2371,'extractedDelta','ledger.json')):
    for h,i,j,rs in load(S/f'EXP{n}'/f)[k]:
        assert j is None
        used[h,i].extend((a,z) for a,z,*_ in rs)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in load(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,z))
scope={(h,i,a,z):(c,l,r,n) for h,i,c,a,z,l,r,n,k in load(S/'EXP2186/scope.json')['rows']}
ans=[]
for h,i,c,cfg,a,z,p,s,q,e,d,b in load(P)['rows']:
    code,L,R,n=scope.pop((h,i,a,z));assert code==c and a<=p<p+45<s<q<e<z<=n
    assert b['nonzeroPair1'] and b['uniqueHistory'] and b['historyExactPair1'] and b['sameLightPair1']
    assert not any(b['shiftPair1']+b['shiftHistoryPair1'])
    for offset,role in ((29,'savedReleaseLE32'),(41,'savedBuildDateCodeLE32')):
        x=p+offset;y=x+4
        assert not any(x<q and v<y for v,q in used[h,i])
        used[h,i].append((x,y))
        ans.append([h,i,x,y,'environmentTail.'+role,'outside',a,z,L,R,d])
assert not scope and len(ans)==190
print(json.dumps(sorted(ans),separators=(',',':')))
