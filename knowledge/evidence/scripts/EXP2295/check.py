from pathlib import Path
from collections import Counter
import json,lzma,sys

S=Path(sys.argv[1])
T=json.load(lzma.open(S/'EXP1688/proof.json.xz'))
key=lambda r:tuple(r[k] for k in ('h','stream','frame'))
prior={key(r):r for r in T['frames']}
old=json.load(lzma.open(S/'EXP2271/original.json.xz'))
lookup={(r['h'],r['digest']):(r['streamDigest'],r['config']) for r in old}
counts=Counter();groups=Counter();rows=[];padded=[];uniq=set()
for f in json.load(sys.stdin):
    k=key(f)
    control=prior.pop(k)
    assert not f.get('refusal')
    assert [f[z] for z in ('expandedDigest','streamDigest','config','code','bytes')]==[control[z] for z in ('expandedDigest','streamDigest','config','code','bytes')]
    dup=lookup.get((f['h'],f['expandedDigest']))
    counts.update(f['counts']);counts['frames']+=1
    counts['frames shared with ordinary']+=dup is not None
    rows.append([*k,f['code'],f['config'],f['expandedDigest'],f['streamDigest'],dup,f['counts']])
    for a in f['rows']:
        assert a['state'].startswith('strict') and all(a['controlsRejected'])
        p=(k,a['surface'],a['axis'])
        assert p not in uniq
        uniq.add(p)
        k0,o,z=a['knots'];m0,p,q=a['multiplicities'];ns=a['physical']-a['declared']
        assert o+8*a['physical']==z and p+2*a['physical']==q
        groups[f['code'],a['axis'],ns]+=1
        padded.append([*k,f['code'],f['expandedDigest'],dup,a])
assert not prior and len(rows)==289
print(json.dumps(dict(counts=counts,groups=[[*k,n] for k,n in sorted(groups.items())],
   padded=sorted(padded,key=lambda x:(x[0],x[1],x[2],x[-1]['surface'],x[-1]['axis'])),
   frames=sorted(rows)),sort_keys=True,separators=(',',':')))
