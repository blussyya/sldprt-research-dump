"""Separate exact local curve brackets from saved trim and vertex points."""
from collections import Counter
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(name):return json.loads((p/name).read_text())
r,q=read('proof-64.json'),read('proof-96.json')
assert len(r)==len(q)==7 and {x['edge']for x in r}=={4349,4353,4369,4381,6264,8204,8236}
assert all(x['status']=='local piecewise root box' and x['xCells']==2 and x['orientationOK'] and not x['reversedOrientationOK'] for x in r)
for a,b in zip(r,q,strict=True):
 for k in a:
  if k not in ('orderedEndpointUpperMetres','chartUpperMetres'):assert a[k]==b[k],k
 assert all(y<=x for x,y in zip(a['orderedEndpointUpperMetres'],b['orderedEndpointUpperMetres']))
 assert b['chartUpperMetres']<=a['chartUpperMetres']
T=Counter(regularCells=sum(x['regularCells']for x in r),chartInside=sum(x['chartInside']for x in r),
          chartOutside=sum(x['chartOutside']for x in r),changedSeeds=sum(len(x['changedSeeds'])for x in r))
assert T==dict(regularCells=186,chartInside=28,chartOutside=0,changedSeeds=8)
for key,kind in (('vertex','storedVertexCylinder'),('trim','storedTrimCylinder')):
 radii=[a for x in r for a in x[kind]]
 assert len(radii)==14 and all(a['sign'] and a['interval'][0]>0 for a in radii)
 T[key+'Nonzero']=len(radii)
 T[key+'LowerMetres']=min(a['interval'][0]for a in radii)
 T[key+'UpperMetres']=max(a['interval'][1]for a in radii)
delta=[a for x in r for a in x['storedTrimToVertex']]
assert sum(a[0]>0 for a in delta)==13
T['differentTrimVertex']=13
T['trimVertexLowerMetres']=min(a[0]for a in delta if a[0]>0)
T['trimVertexUpperMetres']=max(a[1]for a in delta)
T['maxVertexToRootUpperMetres']=max(max(x['orderedEndpointUpperMetres'])for x in r)
T['maxChartToRootUpperMetres']=max(x['chartUpperMetres']for x in r)
near=[z for x in read('adjacency.json')for y in x['bounds']for z in y['candidates']]
assert len(near)==21 and not any(x['exactWholeBoundary']for x in near)
T['adjacentPlaneChecks']=len(near)
T['exactWholeBoundariesFromAdjacentPlanes']=sum(a['exactWholeBoundary']for a in near)
print(json.dumps(T,sort_keys=True,separators=(',',':')))
