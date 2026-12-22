from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

S,E,R=map(Path,sys.argv[1:4])
read=lambda p:json.loads(p.read_bytes())
P=S/'EXP2408/ledger.json'
if not P.exists():P=Path(sys.argv[4])
A=read(P)
base=A['offsetNamespaces']
D=sha256(R.read_bytes()).hexdigest()
assert A['through']==2408 and A['rankSHA256']==D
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

for h,i,j,rr in A['extractedDelta']:
    assert j is None
    used[h,i].extend((a,b) for a,b,*_ in rr)
W={(h,i,a,z):c for h,i,c,a,z,l,r,_,k in read(R)['rows']
   if (l,r,k)==('topologyReference.namingSavedSecond','topologyReference.shortTag','Config-N-ResolvedFeatures')}
out=[]
for h,i,c,a,z,p,q,src,shift,rf in read(E/'original.json')['rows']:
    assert W[h,i,a,z]==c and not shift
    if z-a!=42 or p-a!=4 or q-p!=16:continue
    assert any(e<a for e in src)
    assert not any(p<y and x<q for x,y in used[h,i])
    used[h,i].append((p,q))
    out.append([h,i,p,q,'topologyNamingRecord.exactSavedBitsRepeat','outside',a,z,rf])
assert len(out)==100
print(json.dumps(sorted(out),separators=(',',':')))
