from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

S,P,U=map(Path,sys.argv[1:])
D=Path(__file__).resolve().parent
prev=lzma.decompress((S/'EXP1977/residual.ndjson.xz').read_bytes())
assert sha256(prev).hexdigest()=='6e1cfd0cd6f914e9f98066c45ed46a4fc549105a67afbdb94026e53794169a04'
delta=(D/'delta.json').read_bytes()
assert sha256(delta).hexdigest()=='1e5a5fb15e85682531040385a1d9a197dc011c4819d7ad56c0b953ad8bf618bc'
groups={}
for h,i,j,spans in json.loads(delta):
    for a,z,k,exp,mode in spans:
        assert exp==2027 and mode=='plain' and (h,i,j,a,z) not in groups
        groups[h,i,j,a,z]=k
assert len(groups)==12 and sum(z-a for h,i,j,a,z in groups)==21
after=bytearray(); removed=Counter(); left=Counter()
for row in map(json.loads,prev.splitlines()):
    h,i,j,fields=row; keep=[]
    for a,z,k,typ in fields:
        p=(h,i,j,a,z)
        if p in groups:
            assert (k,typ,z-a) in {('FIN.curve','p',2),('FIN.edge','p',2),('FIN.other','p',2),('FIN.sense','c',1)}
            del groups[p];removed[k+'|'+typ]+=z-a
        else:
            keep.append([a,z,k,typ]);left[k+'|'+typ]+=z-a
    after.extend((json.dumps([h,i,j,keep],separators=(',',':'))+'\n').encode())
assert removed == {'FIN.curve|p':6,'FIN.edge|p':6,'FIN.other|p':6,'FIN.sense|c':3} and not groups
assert sum(left.values())==78008 and len(after.splitlines())==289 and left['INTERSECTION_DATA.values|f']==70928
P.write_bytes(after)
U.write_text(json.dumps(dict(frames=289,remaining=78008,previous=78029,addition=21,
                            byField=left,removedByField=removed,residualSHA256=sha256(after).hexdigest()),
                        sort_keys=True,separators=(',',':'))+'\n')
