"""Extract the raw knot-type slot while retaining the other numerical enums as evidence only."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

proof,prior=map(Path,sys.argv[1:])
base={(r['h'],r['stream'],r['frame']):r for r in json.loads(lzma.decompress(prior.read_bytes()))['frames']}
C=Counter()
rows=[]
for r in json.loads(lzma.decompress(proof.read_bytes())):
    h,i,j=k=(r['h'],r['stream'],r['frame'])
    p=base.pop(k)
    assert all(r[x]==p[x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
    v=[]
    for a in r['associations']:
        *meta,fields,kind=a
        (at,code),_,_=fields
        assert 0<=at<p['bytes'] and code in (1,4,5,6)
        C[code]+=1
        v.append([at,at+1,'localNurbsCurve.knotTypeStoredCodeU8',1767,'plain'])
    v.sort()
    assert all(t[1]<=s[0] for t,s in zip(v,v[1:]))
    if v:
        rows.append([h[:8],i,j,v])
assert not base and len(rows)==48 and C=={1:3,4:348,5:3242,6:444}
print(json.dumps(sorted(rows),separators=(',',':')))
