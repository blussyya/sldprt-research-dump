"""Bind curve array and native null pointers to the checked frame offsets."""
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

proof,prior=map(Path,sys.argv[1:])
base={(p['h'],p['stream'],p['frame']):p for p in json.loads(lzma.decompress(prior.read_bytes()))['frames']}
counts=Counter()
rows=[]
for r in json.loads(lzma.decompress(proof.read_bytes())):
    h,i,j=k=(r['h'],r['stream'],r['frame'])
    p=base.pop(k)
    assert all(p[x]==r[x] for x in ('bytes','offsets','streamDigest','expandedDigest','code','config'))
    assert len(r['roles'])==4*len(r['associations'])
    assert r['counts'].get('typedTripleShiftMatches',0)==0
    s=[]
    for a,z,n in r['roles']:
        assert 0<=a<z<=p['bytes'] and z-a in (2,4)
        counts[n]+=z-a
        s.append([a,z,n,1759,'plain'])
    if s:
        assert all(x[1]<=y[0] for x,y in zip(s,s[1:]))
        rows.append([h[:8],i,j,s])
assert not base and len(rows)==48
assert counts=={'localNurbsCurve.controlArrayPointer':9700,
    'localNurbsCurve.knotMultiplicityArrayPointer':9700,
    'localNurbsCurve.knotArrayPointer':9700,
    'localCurveData.literalNullAnalyticFormPointer':8074}
raw=json.dumps(sorted(rows),separators=(',',':'))+'\n'
print(sha256(raw.encode()).hexdigest(),file=sys.stderr)
sys.stdout.write(raw)
