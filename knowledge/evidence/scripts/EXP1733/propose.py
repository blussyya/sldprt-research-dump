"""Name exact unambiguous original/extended spline domain intervals."""
import json
import lzma
from pathlib import Path
import sys

p,x=map(Path,sys.argv[1:3])
frames={(r['h'],r['stream'],r['frame']):r for r in json.loads(lzma.decompress(x.read_bytes()))['frames']}
rows=[];spans=0;rejected=0;axis_ties=0
for f in json.loads(lzma.decompress(p.read_bytes())):
    h,i,j=(f[k]for k in ('h','stream','frame'));q=frames[h,i,j]
    assert all(f[a]==q[a] for a in ('code','config','streamDigest','expandedDigest','bytes'))
    out=[]
    for r in f['records']:
        for key,a,z,source,match,swapped,reverse,outer,kinds,shift,lengths,counts,direction,ordered in r['parts']:
            assert z-a==16 and 0<=a<z<=f['bytes']
            assert key in ('original_uint','original_vint','extended_uint','extended_vint')
            assert ordered and not any(repeated for d,repeated in shift)
            assert len(source)==2 and source[0]<source[1]
            if not match:
                rejected+=1
                continue
            if swapped:
                axis_ties+=1
                continue
            assert not reverse and outer and direction==[0,0]
            k,axis=key.split('_')
            label='surfaceDomain.'+k+axis[0].upper()+'ExactKnotIntervalBE64Pair'
            out.append([a,z,label,1733,'plain']);spans+=1
    if out:rows.append([h[:8],i,j,sorted(out)])
assert spans==2711 and rejected==129 and axis_ties==528
assert all(all(v[1]<=w[0]for v,w in zip(p,p[1:]))for *_,p in rows)
print(json.dumps(sorted(rows),separators=(',',':')))
