from pathlib import Path
import json
import sys

D=Path(sys.argv[1])
O,A=[json.loads((D/f'{m}.json').read_bytes()) for m in ('optional','original')]
assert O['h']==A['h'] and O['digest']!=A['digest'] and O['streamDigest']!=A['streamDigest']
S={r['sameWordCheck']['fourXYZ']:r for r in A['rows']}
pairs=[]
for r in O['rows']:
    q=S.pop(r['sameWordCheck']['fourXYZ'])
    assert r['curve']!=q['curve'] and r['count']==q['count']
    assert r['sameWordCheck']==q['sameWordCheck']
    assert all(r[k]==q[k] for k in ('end','limit','previous','start','disjointXYZCells','squaredDistanceLowerBin'))
    pairs.append([r['curve'],q['curve'],r['squaredDistanceLowerBin'],r['disjointXYZCells']])
assert not S and len(pairs)==6
print(json.dumps(dict(duplicateGeometryObservations=6,matchedTypedWordGroups=3,rows=sorted(pairs)),
                 sort_keys=True,separators=(',',':')))
