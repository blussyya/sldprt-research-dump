from collections import Counter
import json
from pathlib import Path
import sys

p=Path(sys.argv[1])


def read(s):
    return list(map(json.loads,(p/s).read_text().splitlines()))


def key(r):
    return r['h'],r['edge']


all_=read('all-45.ndjson')
assert len(all_)==len({key(r) for r in all_})==147
assert all(r['group']=='original' and r['config']==0 and r['prior']['withinChart']==0 for r in all_)
assert Counter(Counter(r['nativeDigest'] for r in all_).values())=={1:23,2:62}
passed={key(r):r for r in all_ if r['status']=='whole root chain'}
failed=[r for r in all_ if key(r) not in passed]
assert len(passed)==145 and len({r['nativeDigest'] for r in passed.values()})==83
assert {r['edge'] for r in failed}=={1682,11522}
assert all(r['status']=='basis is not C2 at an interior knot' for r in failed)
assert all(r['boxes']==64 and r['joins']==63 and r['heldInOpenCells']==0 for r in passed.values())
assert sum(r['heldOutsideOrOnCellBoundary'] for r in passed.values())==94
assert max(max(r['endpointUpperZeptometres']) for r in passed.values())==185392594479
assert all(r['rootEndpointOrientationSigns']==r['inverseVertexParameterOrientationSigns']==[1,1]
           for r in passed.values())
assert sum(any(r['storedTolerances']['vertexTolerances']) for r in all_)==6
repeat=read('repeat-65.ndjson')
assert len(repeat)==5 and all(r==passed[key(r)] for r in repeat)
reverse=read('reverse-45.ndjson')
assert len(reverse)==4
assert all(r['rootEndpointOrientationSigns']==r['inverseVertexParameterOrientationSigns']==[-1,-1] and
           r['endpointUpperZeptometres']==passed[key(r)]['endpointUpperZeptometres'] and
           r['joins']==passed[key(r)]['joins'] for r in reverse)
print('145/147 selected local chains without in-cut chart, all with two matching orientation signs.')
