from pathlib import Path
from collections import defaultdict
import json,sys

D=json.loads(Path(sys.argv[1]).read_bytes())
occupancy=defaultdict(list)
out=[]
for h,code,cfg,digest,p in D['padded']:
    assert p['physical']-p['declared']==2 and not p['periodic'] and p['directOwner']=='literal null'
    assert p['ownerSlot'][0]==0 and p['ownerSlot'][2]-p['ownerSlot'][1]==2 and all(p['controlsRejected'])
    [[i,n,f,a,z]]=p['inbound']
    assert (n,f)==('SP_CURVE','b_curve') and a<z and z-a in (2,4)
    q,k,x=p['knots']; t,m,y=p['multiplicities']
    for j in range(p['declared'],p['physical']):
        K=(k+8*j,k+8*(j+1))
        M=(m+2*j,m+2*(j+1))
        assert K[1]<=x and M[1]<=y
        occupancy[h,digest].extend([K,M])
        out.append([h,code,cfg,digest,p['surface'],p['nurbs'],i,q,*K,t,*M])
assert len(out)==48
assert all(all(l[1]<=r[0] for l,r in zip(sorted(a),sorted(a)[1:])) for a in occupancy.values())
assert sum(z-a for k,v in occupancy.items() for a,z in v)==480
print(json.dumps(sorted(out),sort_keys=True,separators=(',',':')))
