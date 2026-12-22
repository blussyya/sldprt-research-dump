from collections import defaultdict
from pathlib import Path
import json,sys

rank,ledger,repeats=map(Path,sys.argv[1:4])
load=lambda path:json.loads(path.read_bytes())
W=defaultdict(list)
for h,i,c,a,z,l,r,*_ in load(rank)['rows']:
    if (l,r)==('copiedNamingLink.savedSecond','featureClassLiteral.newClassTag'):
        W[h,i].append((a,z))
assert sum(map(len,W.values()))==115
L=load(ledger)
assert L['through']==2408
for h,i,j,rows in L['extractedDelta']:
    assert j is None
    assert all(not (x<z and a<y) for x,y,*_ in rows for a,z in W[h,i])
for h,i,x,y,*_ in load(repeats):
    assert all(not (x<z and a<y) for a,z in W[h,i])
print('No intersection with EXP2408 or the EXP2414 proposal.')
