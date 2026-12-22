from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys

S,D,R=map(Path,sys.argv[1:4])
load=lambda p:json.loads(p.read_bytes())
rank={(h,i,a,z):c for h,i,c,a,z,l,r,n,k in load(R)['rows']
      if (l,r,k)==('checkedCopiedName.nativeWord7','feature.name','Config-N-ResolvedFeatures')}
used=defaultdict(list)
for n,k,f in ((2181,'delta','delta-and-ledger.json'),*((n,'extractedDelta','ledger.json')for n in
    (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417))):
    q=load(S/f'EXP{n}'/f)
    if n==2417:assert q['through']==2417 and q['rankSHA256']==sha256(R.read_bytes()).hexdigest()
    for h,i,j,rows in q[k]:
        assert j is None
        used[h,i].extend((a,z) for a,z,*_ in rows)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,z,*_ in load(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,z))
O=[]
for h,i,c,cfg,a,z,p,q,src,shift,rf in load(D/'original.json')['rows']:
    assert rank[h,i,a,z]==c and a<=p<q<=z
    overlaps=sum(a0<q and p<z0 for a0,z0 in used[h,i])
    assert not overlaps and not shift and q-p==40 and any(y<=a for x,y in src)
    assert (z-a,p-a) in ((500,92),(500,156),(520,100))
    O.append([h,i,p,q,'topologyReferencePrefix.exactSavedBitsRepeat','outside',a,z,rf])
assert len(O)==5
print(json.dumps(sorted(O),separators=(',',':')))
