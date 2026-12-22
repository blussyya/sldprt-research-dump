from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

s, rank = map(Path, sys.argv[1:])
rank0 = rank.read_bytes()
prior = json.loads((s/'EXP2169/ledger.json').read_bytes())['offsetNamespaces']
rows = defaultdict(list)
for h,i,c,a,z,l,r,limit,kind in json.loads(rank0)['rows']:
    rows[h,i].append((a,z,l,r,limit,kind))
widths = Counter()
accepted = defaultdict(list)

def accept(h,i,a,z,experiment,expected_role,flanks):
    within = [r for r in rows[h,i] if r[0]<=a<z<=r[1]]
    r, = within
    assert r[-1]==expected_role and r[1]<=r[-2]
    if flanks is not None:
        assert r[:4]==flanks
    assert all(z<=x or y<=a for x,y,_,_ in accepted[h,i])
    accepted[h,i].append((a,z,experiment,expected_role))
    widths[experiment,expected_role]+=z-a

rf = json.loads((s/'EXP2181/delta-and-ledger.json').read_bytes())
for h,i,j,records in rf['delta']:
    assert j is None
    for a,z,label,n,old in records:
        assert n==2181 and label=='feature.namedBoundaryLiteral.declaration' and old=='outside'
        accept(h,i,a,z,n,'Config-N-ResolvedFeatures',None)
        r, = [r for r in rows[h,i] if r[0]<=a<z<=r[1]]
        assert r[1]==z and r[2:4]==('copiedNamingLink.savedSecond','feature.name')
for h,i,a,z,label,old,l,r,left,right in json.loads((s/'EXP2186/proposal.json').read_bytes()):
    assert z-a==4 and label=='configEnvironmentTail.emptyCString' and old=='outside'
    accept(h,i,a,z,2186,'Config-N',(l,r,left,right))
assert widths=={(2181,'Config-N-ResolvedFeatures'):68,(2186,'Config-N'):380}
assert sum(map(len,accepted.values()))==99
new = dict(prior,extracted=prior['extracted']-sum(widths.values()),
           ordinaryConfig=prior['ordinaryConfig']-widths[2186,'Config-N'],
           resolvedFeatures=prior['resolvedFeatures']-widths[2181,'Config-N-ResolvedFeatures'])
assert new==dict(extracted=6624317,ordinaryConfig=783439,resolvedFeatures=3693804,
                 staticExpanded=671,optionalLocalBodies=77832,optionalIntersectionData=70784)
print(json.dumps(dict(through=2188,rankSHA256=sha256(rank0).hexdigest(),offsetNamespaces=new,
                      added=[list(k)+[v] for k,v in sorted(widths.items())]),sort_keys=True,separators=(',',':')))
