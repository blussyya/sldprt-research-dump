"""Add the verified sense octets without changing their geometric meaning."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

obs,prior,base=map(Path,sys.argv[1:])
load=lambda p:lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes()
raw=load(prior)
assert sha256(raw).hexdigest()=='1d09abc43947e980e646bc5b186bbc2fed862e354d1db678d62493ddf56e213d'
scope={tuple(q[k] for k in ('h','stream','frame')):q for q in json.loads(load(base))['frames']}
R={(h,s,i):rows for h,s,i,rows in map(json.loads,raw.splitlines())}
assert len(scope)==289 and scope.keys()==R.keys()
A={'BLENDED_EDGE','BLEND_BOUND','B_SURFACE','CONE','ELLIPSE','SPHERE','SPUN_SURF','SWEPT_SURF','TORUS'}
totals=Counter();out=[]
for h,s,i,sd,ed,rows in json.loads(load(obs))['frames']:
    key=h,s,i
    q=scope[key];assert (q['streamDigest'],q['expandedDigest'])==(sd,ed)
    expected={(a,z,k) for a,z,k,t in R[key] if t=='c' and k.split('.')[-1]=='sense' and k.split('.')[0] in A}
    passed=[]
    for _,k,a,v,_ in rows:
        assert k in A and v in (43,45)
        expected.remove((a,a+1,k+'.sense'))
        passed.append([a,a+1,'local'+k+'.sense.literal'+('Plus' if v==43 else 'Minus')+'Octet',1869,'plain'])
        totals[k]+=1
    assert not expected and all(a[1]<=b[0] for a,b in zip(passed,passed[1:]))
    out.append([*key,ed,passed])
assert totals=={'BLENDED_EDGE':2,'BLEND_BOUND':4,'B_SURFACE':843,'CONE':396,'ELLIPSE':122,'SPHERE':48,'SPUN_SURF':342,'SWEPT_SURF':5,'TORUS':125}
print(json.dumps(out,separators=(',',':')))
