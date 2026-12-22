from pathlib import Path
from collections import Counter
import json,lzma,sys

S=Path(sys.argv[1]); group=sys.argv[2]
src=S/'EXP2271'/f'{group}.json.xz'
before={r['h']:r for r in json.load(lzma.open(src))}
out=json.load(sys.stdin)
counts=Counter(); groups=Counter(); padded=[]; frames=[]
for f in out:
    x=before.pop(f['h'])
    for z in ('h','group','code','config','status','digest','streamDigest'):
        assert f.get(z)==x.get(z)
    counts.update(f['counts'])
    frames.append([f['h'],f['code'],f['config'],f['digest'],f['streamDigest'],f['counts']])
    for a in f['rows']:
        assert a['axis']=='curve' and len(a['controlsRejected'])==6
        n=a['physical']-a['declared']
        k0,o,z=a['knots'];m0,p,q=a['multiplicities']
        assert n>0 and o+8*a['physical']==z and p+2*a['physical']==q
        role=a['directOwner']
        groups[f['code'],n,a['state'],role]+=1
        padded.append([f['h'],f['code'],f['config'],f['digest'],a])
assert not before and len(frames)==(214 if group=='original' else 1000)
print(json.dumps(dict(group=group,counts=counts,groups=[[*k,v]for k,v in sorted(groups.items())],
                      padded=sorted(padded,key=lambda r:(r[0],r[4]['surface'])),frames=sorted(frames)),
                 sort_keys=True,separators=(',',':')))
