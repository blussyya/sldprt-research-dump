"""Get the exact prior atlas labels on the linked native name lists."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'EXP1614'))
import coverage as P

Q=json.loads(Path(sys.argv[2]).read_text())['rows']
wanted={(r['file'],r['stream']):r for r in Q}
assert len(wanted)==2
lookup={(h[:8],i):(h,size,wanted[h,i])for h,(_,_,_,_,ss) in P.read(186,'atlas').items()
        for i,(fam,size,_) in enumerate(ss)if (h,i) in wanted and fam=='Config-N-ResolvedFeatures'}
assert len(lookup)==len(wanted)
led={(h,i):r for h,i,r in P.read(186,'ledger')if (h,i) in lookup}
for exp in P.ATLAS_DELTAS:
    for h,i,j,d in P.checked(exp,'delta'):
        if j is None and (h,i) in lookup:
            led[h,i]=P.merge(led[h,i],d,lookup[h,i][1])
out=[]
for q in Q:
    h,i=q['file'],q['stream']
    chain=led[h[:8],i]
    out.append([h,i,[r for r in chain if r[0]<q['end'] and q['wrapper']<r[1]]])
print(json.dumps(out,separators=(',',':')))
