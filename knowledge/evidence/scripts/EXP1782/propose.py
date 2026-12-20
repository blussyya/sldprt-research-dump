"""Verify the typed null alternative-form slots against the exact native frame index."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

proof,prior=map(Path,sys.argv[1:])
base={(r['h'],r['stream'],r['frame']):r for r in json.loads(lzma.decompress(prior.read_bytes()))['frames']}
counts=Counter()
out=[]
for r in json.loads(lzma.decompress(proof.read_bytes())):
    h,i,j=k=(r['h'],r['stream'],r['frame'])
    f=base[k]
    assert all(r[x]==f[x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
    rows=[]
    for s in r['rows']:
        assert len(s['forms'])==4
        for role,a,z,t,target,_,tag in s['forms']:
            assert t==63 and target=='literalNull' and z-a==2
            assert 0<=tag<tag+1<=a<z<=f['bytes']
            rows.append([tag,tag+1,'surfaceData.'+role+'.literalQuestionMarkTypeOctet',1782,'plain'])
            rows.append([a,z,'surfaceData.'+role+'.literalNullPointerBE16',1782,'plain'])
            counts['bytes']+=3;counts['slots']+=2
    rows.sort()
    assert all(p[1]<=q[0] for p,q in zip(rows,rows[1:]))
    out.append([h[:8],i,j,rows])
assert len(out)==25 and counts==dict(bytes=10116,slots=6744)
print(json.dumps(sorted(out),separators=(',',':')))
