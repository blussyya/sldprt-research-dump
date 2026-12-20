"""Join raw archived sample coordinates to their own typed EDGE end vertices."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def raw(r):
    x=bytes.fromhex(r['word'])
    assert len(x)==r['end']-r['at'] and len(x)%24==0
    return x


prior={(f['h'],f['stream'],f['frame']):{(a,z)for a,z,_ in f['candidateSpans']}
       for f in json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))['frames']}
positive=[]; counts=Counter(); verified=[]
for f in json.load(sys.stdin):
    k=f['h'],f['stream'],f['frame']
    for c in f['C']:
        z=c['chart']; ends=c['endpoint']
        if not z or not ends or z['n']<2:
            counts['rejectedFraming']+=1;continue
        d=raw(z['position']);n=len(d)//24
        v=[raw(r[-1])for r in ends['refs']]
        assert len(v)==2 and all(len(x)==24 for x in v)
        counts['ownedCurves']+=1
        hits=[[j for j in range(n) if d[24*j:24*j+24]==x]for x in v]
        order=None
        if hits==[[0],[n-1]]:order='direct'
        elif hits==[[n-1],[0]]:order='reverse'
        counts['pairExactUnique']+=order is not None
        counts['nonuniqueOrInterior']+=any(len(h)>1 or (h and h[0] not in (0,n-1))for h in hits)
        if order:counts[order]+=1
        for vi,h in enumerate(hits):
            if len(h)!=1 or h[0] not in (0,n-1):continue
            ix=h[0];base=ix*24
            shifts=[u for u in (-4,-2,2,4)if 0<=base+u<=len(d)-24]
            assert all(d[base+u:base+u+24]!=v[vi] for u in shifts)
            a=z['position']['at']+base;candidate=(a,a+24)
            counts['endpointRows']+=1
            if candidate in prior[k]:
                counts['previouslyExact']+=1
                verified.append([*k,c['index'],z['index'],ends['edge'],ends['owner'],*ends['refs'][vi][:3],ix,*candidate,order,shifts,f['streamDigest'],f['expandedDigest']])
                continue
            counts['newEndpointRows']+=1
            positive.append([*k,c['index'],z['index'],ends['edge'],ends['owner'],*ends['refs'][vi][:3],ix,*candidate,order,shifts])
print(json.dumps(dict(counts=counts,rows=positive,verified=verified),sort_keys=True,separators=(',',':')))
