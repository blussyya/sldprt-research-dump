import collections
import json
from pathlib import Path
import sys

p=Path(sys.argv[1])


def read(file):
    return [json.loads(x) for x in (p/file).read_text().splitlines()]


a=read('all-wide-45.ndjson')
assert len(a)==len({(x['h'],x['edge']) for x in a})==38
assert a==read('all-wide-65.ndjson')
groups=collections.Counter(r['nativeDigest'] for r in a)
assert len(groups)==28 and collections.Counter(groups.values())=={1:18,2:10}
assert all(groups[r['nativeDigest']]==r['sameRawProofOccupants'] for r in a)
s=[r for r in a if r['status']=='whole root chain']
f=[r for r in a if r not in s]
assert len(s)==37 and len({r['nativeDigest'] for r in s})==27
assert len(f)==1 and f[0]['edge']==11249 and f[0]['status']=='basis is not C2 at an interior knot'
assert sum(r['boxes'] for r in s)==2372 and sum(r['joins'] for r in s)==2335
assert all(r['boxes']==64+r['splits'] and r['joins']==r['boxes']-1 for r in s)
assert sum(r['splits'] for r in s)==4
assert sum(r['heldInOpenCells'] for r in s)==45
assert max(max(r['endpointUpperZeptometres']) for r in s)==185392594479
assert max(r['heldPointUpperZeptometres'] or 0 for r in s)==12413843
assert all(r['storedTolerances']=={'edgeTolerance':None,'vertexTolerances':[None,None],
                                  'bodyResolution':'3a8c30e28e79453e'} for r in a)
controls=read('opposite-45.ndjson')
assert len({r['nativeDigest'] for r in controls})==3
assert not any(r['status']=='whole root chain' and max(r['endpointUpperZeptometres'])<=10**12
               for r in controls)
print('37/38 actual EDGE records; 27/28 exact definitions, 2,335 joined boundaries, 45 held-out chart points.')
