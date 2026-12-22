from hashlib import sha256
from pathlib import Path
import json,sys
s,p=map(Path,sys.argv[1:3]); raw=p.read_bytes()
assert sha256(raw).hexdigest()==json.load(open(s/'EXP2200/ledger.json'))['rankSHA256']
old={}
for h,i,j,rr in json.load(open(s/'EXP2181/delta-and-ledger.json'))['delta']:
 assert j is None
 old[h,i]=rr
R=[]
for r in json.loads(raw)['rows']:
 h,i,c,a,z,l,k,n,role=r
 if (l,k,role)!=('topologyReference.namingSavedSecond','directNameCopyFrame.classTag','Config-N-ResolvedFeatures') or z-a!=20:continue
 assert all(y<=a or z<=x for x,y,*_ in old.get((h,i),()))
 R.append(r)
assert len(R)==261
print(json.dumps(dict(rows=R),separators=(',',':')),end='')
