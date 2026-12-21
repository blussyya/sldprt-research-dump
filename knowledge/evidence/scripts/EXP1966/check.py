from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

P=Path(sys.argv[1])
new=json.load(sys.stdin)
old=json.load(lzma.open(P/'EXP1862/final-proof.xz'))
def key(f):return f['h'],f['stream'],f['frame']
p={key(f):f for f in old}
counts=Counter()
rows=[]
refusals=[]
for f in new:
    previous=p.get(key(f))
    if not f['accepted'] and not f['refused']:
        continue
    assert previous is not None
    assert f['expandedDigest']==previous['expandedDigest'] and f['streamDigest']==previous['streamDigest']
    oldNext={(a,z):[reason,target,scope] for a,z,k,reason,target,scope in (v for v in previous['refused'] if v[2]=='FIN.next_at_vx')}
    for a,z,k,target,role,scope,controls in f['accepted']:
        assert k=='FIN.next_at_vx' and z==a+2 and target==0 and not any(controls)
        r,t,s=oldNext[a,z]
        assert t==0 and s==scope[:7]
        assert scope[7] is None and scope[8] is None
        counts[role]+=1
        rows.append([*key(f),f['config'],f['code'],f['expandedDigest'],a,z,role,scope,controls])
    for a,z,k,reason,*other in f['refused']:
        assert k!='FIN.next_at_vx'
        refusals.append([*key(f),a,z,k,reason])
assert len(new)==289 and len(rows)==562 and len({x[0] for x in rows})==14 and len(refusals)==12
assert counts=={'attachedPairedNullVertexNoSuccessor':544,'unloopedPairedNullVertexNoSuccessor':18}
print(json.dumps({'counts':counts,'rows':rows,'refusals':refusals,'priorScopeRows':len(old)},separators=(',',':'),sort_keys=True))
