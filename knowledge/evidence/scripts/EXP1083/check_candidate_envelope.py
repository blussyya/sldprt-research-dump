"""Check the numeric triplet's repeated archive envelope, without display bytes."""
from collections import Counter
from hashlib import sha256
import json,math,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs
root,maps,anchor_root,anchor_maps=map(Path,sys.argv[1:])
suffix=None
for f in inputs(anchor_root,anchor_maps):
 if f['sha'].startswith('3edbf014'):
  s=next(s for s in f['streams']if s['id']==9)
  p=50413
  suffix=s['data'][p+8:p+108]
  assert s['data'][p-20:p-16]==bytes.fromhex('fffeff00')
  break
assert suffix is not None and len(suffix)==100
R=[];C=Counter()
for f in inputs(root,maps):
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data'];i=b.find(suffix)
  while i>=0:
   if i>=28 and b[i-28:i-24]==bytes.fromhex('fffeff00'):
    v=struct.unpack_from('<3d',b,i-24)
    if all(math.isfinite(x) and abs(x)<100 for x in v):
     C[(f['version'],v[-1]<0,v[-1]==0,v[-1]==0.02)]+=1
     R.append(dict(file=f['sha'],stream=s['id'],code=f['version'],start=i-28,
       sign=['neg'if x<0 else 'pos'if x>0 else 'zero'for x in v],
       pairOneTenthAndPointZeroTwo=v[-2:]==(.0001,.02),lastIsPointZeroTwo=v[-1]==.02,
       spanDigest=sha256(b[i-28:i+100]).hexdigest()))
   i=b.find(suffix,i+1)
print(json.dumps(dict(counts=[[list(k),v]for k,v in sorted(C.items())],rows=R),indent=1))
