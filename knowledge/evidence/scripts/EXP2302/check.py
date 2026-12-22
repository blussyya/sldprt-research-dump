from pathlib import Path
from collections import Counter
import json,lzma,sys
S,D=map(Path,sys.argv[1:3])
T=json.load(lzma.open(S/'EXP1688/proof.json.xz'))
key=lambda r:tuple(r[k] for k in ('h','stream','frame'))
prior={key(r):r for r in T['frames']}
proof=D/'original.json.xz'
if proof.is_file():
    old=json.load(lzma.open(proof))
else:
    old=json.loads((D/'original-final.json').read_bytes())
lookup={(r[0],r[3]):(r[4],r[2]) for r in old['frames']}
counts=Counter();groups=Counter();rows=[];padded=[]
for f in json.load(sys.stdin):
    k=key(f); c=prior.pop(k)
    assert not f.get('refusal')
    assert [f[z] for z in ('expandedDigest','streamDigest','config','code','bytes')]==[c[z] for z in ('expandedDigest','streamDigest','config','code','bytes')]
    dup=lookup.get((f['h'],f['expandedDigest']))
    counts.update(f['counts']);counts['frames']+=1
    counts['frames shared with ordinary']+=dup is not None
    rows.append([*k,f['code'],f['config'],f['expandedDigest'],f['streamDigest'],dup,f['counts']])
    for a in f['rows']:
        assert a['axis']=='curve' and len(a['controlsRejected'])==6
        n=a['physical']-a['declared']
        k0,o,z=a['knots'];m0,p,q=a['multiplicities']
        assert n>0 and o+8*a['physical']==z and p+2*a['physical']==q
        groups[f['code'],n,a['state'],a['directOwner']]+=1
        padded.append([*k,f['code'],f['expandedDigest'],a])
assert not prior and len(rows)==289
print(json.dumps(dict(counts=counts,groups=[[*k,n] for k,n in sorted(groups.items())],
   padded=sorted(padded,key=lambda x:(x[0],x[1],x[2],x[-1]['surface'])),frames=sorted(rows)),sort_keys=True,separators=(',',':')))
