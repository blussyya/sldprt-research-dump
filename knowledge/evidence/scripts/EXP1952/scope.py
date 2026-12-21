"""Pin the 218-byte ordinary ResolvedFeatures cohort and check intervening deltas."""
import hashlib
import json
import sys
from pathlib import Path

base, scripts = map(Path, sys.argv[1:])
assert hashlib.sha256(base.read_bytes()).hexdigest() == 'e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
scope = [(h,i,c,a,z,n) for h,i,c,a,z,left,right,n in json.loads(base.read_bytes())['rows']
         if (left,right) == ('copiedNamingLink.savedSecond','topologyComponent.innerTag')]
assert len(scope) == 430 and sum(z-a for _,_,_,a,z,_ in scope) == 35381
narrow = [dict(file=h,stream=i,code=c,start=a,end=z,streamSize=n) for h,i,c,a,z,n in scope if z-a == 218]
assert len(narrow) == 20 and len({r['file'] for r in narrow}) == 1
assert {r['code'] for r in narrow} == {18000}
for exp in [1908,1921,1934,1941,1946]:
    for h,i,j,spans in json.loads((scripts/f'EXP{exp}'/'delta.json').read_bytes()):
        assert j is None
        for r in narrow:
            if r['file'][:8] == h and r['stream'] == i:
                assert all(y <= r['start'] or x >= r['end'] for x,y,*_ in spans)
print(json.dumps(dict(rows=narrow),separators=(',',':')))
