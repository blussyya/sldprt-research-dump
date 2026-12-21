import json,lzma,sys
from pathlib import Path
S=Path(sys.argv[1])
h='254343d5'
prior=json.load(lzma.open(S/'EXP1605/proof.json.xz'))
a,=[r for r in prior if r['h'].startswith(h)]
assert a['status']=='not a positive nonsingular torus frame with two rings'
old=json.load(open(S/'EXP2082/inventory.json'))
assert not any(r['fileSHA256']==a['h'] for k in ('solids','sheets','additionalSourceCases') for r in old[k])
catalog=json.load(lzma.open(S/'EXP1448/checked.json.xz'))
r,=[r for r in catalog['rows'] if r['h']==a['h']]
n=r['explicit']
assert r['group']=='net' and r['sel']['selected']==a['config']==0 and r['primaryFaces']==n['faces']==6
assert n['bodies']==1 and n['edges']==6 and n['vertices']==0 and not n['errors']
print(json.dumps([dict(h=r['h'],group=r['group'],code=int(r['code']),sel=r['sel'],counts=[1,6,6,0])]))
