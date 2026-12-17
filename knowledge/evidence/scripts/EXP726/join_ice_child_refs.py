from collections import Counter
import json
import sys

def read(path):
    return json.load(open(path))

checks = [r for path in sys.argv[2:] for r in read(path)['rows']]
indexed = {(d,c,p):r for r in checks for d,_,c,p in [r[:4]]}
counts = Counter()
rows = []
for x in read(sys.argv[1])['edgeEnds']:
    if x[0] != 'iceNodeRead':
        continue
    _,d,c,p,n,a,e,feature,version,children,profile,next_index=x
    r=indexed[d,c,p]
    assert n==a==r[4] and feature==r[7] and r[10]=='Extrusion'
    assert r[-1]=='sameStream'
    assert profile[3]==p
    assert children==[[None,profile[0]]]
    counts['typedNodeAtIndexAnchor'] += 1
    counts['childMatchesPrecedingTypedProfile'] += 1
    rows.append([d,r[1],c,p,n,e,feature,version,profile[0],profile[1],profile[2],next_index])
origins=Counter(r[-1] for r in checks)
assert sum(origins.values())==len(checks) and None not in origins
assert {r[10] for r in checks}=={'Extrusion'}
print(json.dumps(dict(counts=counts,indexOrigins=origins,saveCodes=sorted(set(r[2] for r in checks)),
                      rows=sorted(rows)),indent=2,sort_keys=True))
