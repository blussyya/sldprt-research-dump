from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,sys

raw=Path(sys.argv[2]).read_bytes()
assert sha256(raw).hexdigest()==sys.argv[3]
ledger={}
for h,i,j,ranges in map(json.loads,raw.splitlines()):
    k=h[:8],i,j
    assert k not in ledger and all(x[1]<=y[0] for x,y in zip(ranges,ranges[1:]))
    ledger[k]=(h,ranges,[r[0] for r in ranges])
assert len(ledger)==289
out=defaultdict(list)
counts=Counter()
for h,i,j,c,z,g,a,b,w,fail,slots in json.load(open(sys.argv[1]))['records']:
    assert (b-a)%32==0 and len(slots)==1
    [slot]=slots
    assert w[2*slot] and w[2*slot+1]
    full,ranges,starts=ledger[h,i,j]
    protected={a+32*n+8*col for col,v in enumerate(w) for n,_,_ in v}
    for p in range(a,b,8):
        if ((p-a)//8%4)//2!=slot:continue
        k=bisect_right(starts,p)
        hits=[r for r in ranges[max(k-1,0):k+1] if r[0]<p+8 and p<r[1]]
        if not hits:
            counts['protected' if p in protected else 'other earlier labels']+=1
            continue
        assert p not in protected
        [q]=hits
        assert q[0]<=p<p+8<=q[1] and q[2:]==['INTERSECTION_DATA.values','f']
        s,u=divmod((p-a)//8%4,2)
        out[h,i,j].append([p,p+8,f'intersectionData.sampledSupport{s}Component{u}BE64',1882,'plain'])
        counts['new slots']+=1
for v in out.values():
    v.sort()
    assert all(x[1]<=y[0] for x,y in zip(v,v[1:]))
assert counts['protected']==56
print(json.dumps([[*k,v] for k,v in sorted(out.items())],separators=(',',':')))
print(json.dumps({'ledgerSHA256':sys.argv[3],'counts':counts},sort_keys=True,separators=(',',':')),file=sys.stderr)
