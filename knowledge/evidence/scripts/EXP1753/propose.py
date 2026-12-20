"""Bind the typed list entries to the independently verified frame identities."""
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
    assert r['allLocal'] and not r['sameOrder'] and not r['ascendingDef']
    assert r['counts'][1]==20 and r['shift'][1]==0
    s=[]
    for a,z,n in r['ranges']:
        assert 0<=a<z<=p['bytes'] and z-a in (2,4) and n in ('definitionChainHead','spareNull')
        label='bodyAttributeList.'+n+('PointerBE' if n=='definitionChainHead' else 'PointerBE16')
        s.append([a,z,label,1753,'plain'])
        counts[n]+=1
        counts['bytes']+=z-a
    assert len(s)==20
    assert all(x[1]==y[0] for x,y in zip(s,s[1:]))
    rows.append([h[:8],i,j,s])
assert not base and len(rows)==289 and counts==dict(bytes=11576,definitionChainHead=3583,spareNull=2197)
raw=json.dumps(sorted(rows),separators=(',',':'))+'\n'
print(sha256(raw.encode()).hexdigest(),file=sys.stderr)
sys.stdout.write(raw)
