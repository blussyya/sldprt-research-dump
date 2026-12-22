from hashlib import sha256
from pathlib import Path
from collections import defaultdict,Counter
import json,sys
p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='c5b70e5cd9c793be95f41771cde7300a2da46ccfcdbaee839fb34a35be3dde5d'
r=json.loads(p)
F={h:(c,i,d,s) for h,c,i,d,s,_ in r['frames']}
G=defaultdict(list)
for h,c,i,d,x in r['padded']:
    assert (c,i,d)==F[h][:3] and x['state']=='strict nonperiodic sentinel tail'
    assert x['physical']-x['declared']==2 and x['directOwner']=='literal null' and all(x['controlsRejected'])
    assert len(x['inbound'])==1 and x['inbound'][0][1:3]==['SP_CURVE','b_curve']
    G[h].append(x)
assert len(G)==3 and Counter({F[h][0]:len(v) for h,v in G.items()})=={6000:10,8000:9,16000:5}
print(json.dumps(dict(rows=[dict(h=h,code=c,config=i,digest=d,streamDigest=s,padded=G[h])
                            for h in sorted(G) for c,i,d,s in [F[h]]]),separators=(',',':')))
