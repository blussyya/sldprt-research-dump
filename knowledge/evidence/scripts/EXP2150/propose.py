from collections import defaultdict
from pathlib import Path
import json,sys
D=Path(sys.argv[1])
hold=json.loads((D/'net.json').read_bytes())['literalHits']['0']
out=defaultdict(list)
for h,i,c,a,z,p,q,k,ct in json.loads((D/'original.json').read_bytes())['rows']:
    if not ct or q!=z-2 or not hold.get(k):
        continue
    assert a<=p<q<z and q-p==6+len(k) and ct[:3]==[True,0,0]
    out[h[:8],i].append([p,q,'chooser.'+k+'.literalClass',2150,'outside'])
assert len(out)==3 and sum(z-a for v in out.values() for a,z,*_ in v)==100
print(json.dumps([[h,i,None,sorted(v)] for (h,i),v in sorted(out.items())],separators=(',',':')))
