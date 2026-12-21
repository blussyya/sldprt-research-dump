from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

raw=Path(sys.argv[2]).read_bytes()
assert sha256(raw).hexdigest()=='ea335c5c9d9848e00cd7ffc02a08a783c74b32755ad6ca2e2639bda3f155dcef'
ledger={}
for h,i,j,ranges in map(json.loads,raw.splitlines()):
    k=h[:8],i,j
    assert k not in ledger and all(x[1]<=y[0] for x,y in zip(ranges,ranges[1:]))
    ledger[k]=(ranges,[r[0] for r in ranges])
counts=Counter(); C=Counter()
assert len(ledger)==289
for h,i,j,c,z,g,peers,a,b,n,sd,ed,slots,cause in json.load(open(sys.argv[1]))['targets']:
    ranges,starts=ledger[h,i,j]
    for slot in slots:
        r=[0,0]
        for row in range(n):
            for col in (0,1):
                at=a+32*row+16*slot+8*col
                k=bisect_right(starts,at)
                hits=[t for t in ranges[max(k-1,0):k+1] if t[0]<at+8 and at<t[1]]
                if hits:
                    [x]=hits
                    assert x[0]<=at and at+8<=x[1] and x[2:]==['INTERSECTION_DATA.values','f']
                r[bool(hits)]+=8
        kind=peers[slot][1]
        counts[cause+' '+kind+' coarse bytes']+=r[1]
        counts[cause+' '+kind+' mapped bytes']+=r[0]
        C[cause+' '+kind]+=1
print(json.dumps({'bytes':counts,'uses':C},sort_keys=True,separators=(',',':')))
