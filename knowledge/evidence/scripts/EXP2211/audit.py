import json,sys
from collections import defaultdict
from pathlib import Path
s=Path(sys.argv[1])
p=Path(sys.argv[2])
assert p.read_bytes()==(s/'EXP2194/scope.json').read_bytes()
assert json.load(open(s/'EXP2200/ledger.json'))['through']==2200
known=defaultdict(list)
for e in (2186,2194,2198):
 for h,i,a,z,*_ in json.load(open(s/f'EXP{e}/proposal.json')):
  known[h,i].append((a,z))
R=[r for r in json.load(open(p))['rows'] if r[4]-r[3]==4]
for h,i,c,a,z,l,r,n,k in R:
    assert (l,r,k)==('crossArchiveNaming.storedSecond','crossArchiveNaming.featureClassTag','Config-N')
    assert all(z<=x or y<=a for x,y in known[h,i])
assert len(R)==558
print(json.dumps(dict(current=2200,windows=len(R),bytes=4*len(R)),sort_keys=True,separators=(',',':')))
