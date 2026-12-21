from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys

d=Path(__file__).parent
ref=Path(sys.argv[1])
data=sys.stdin.buffer.read()
out={}
for k,script in [('census','scout.py'),('slant','slant.py'),('sweep','sweep.py')]:
    out[k]=json.loads(subprocess.check_output([sys.executable,'-B',str(d/script),str(ref)],input=data))
assert sum(row[-1]['words'] for row in out['census'])==8910
assert not out['slant']['strictSlantHypothesisComparisons']
sweep=out['sweep']
verified=[]
for row in sweep['hits']:
    h,s,f,curve,carrier,profile,slot,sample,offset,unit,flat,full,wrongCol,wrongSign,shifted,wrongRow=row
    if unit and flat and full and not wrongCol and not wrongSign and not wrongRow and not any(q[1] for q in shifted):
        verified.append([h,s,f,offset,offset+8,curve,carrier,profile,slot,sample])
assert len(verified)==6 and len(set(tuple(z[:5]) for z in verified))==6
assert len({row[7] for row in verified})==2 and len({row[5] for row in verified})==4
assert len({row[-1] for row in sweep['profileSignatures']})==2
out['proposedHalfOpenWords']=sorted(verified)
print(json.dumps(out,separators=(',',':'),sort_keys=True))
