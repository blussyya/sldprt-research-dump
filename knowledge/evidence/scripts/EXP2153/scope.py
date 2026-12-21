import json,lzma,sys
from pathlib import Path
S=Path(sys.argv[1]);h='8f10bdce'
old=json.load(open(S/'EXP2082/inventory.json'))
assert not any(r['fileSHA256'].startswith(h) for k in ('solids','sheets','additionalSourceCases') for r in old[k])
catalog=json.load(lzma.open(S/'EXP1448/checked.json.xz'))
r,=[r for r in catalog['rows'] if r['h'].startswith(h)]
n=r['explicit']
assert r['group']=='net' and r['sel']['selected']==0 and r['primaryFaces']==n['faces']==11
assert n['bodies']==1 and n['edges']==10 and n['vertices']==0 and not n['errors']
print(json.dumps([dict(h=r['h'],group=r['group'],code=int(r['code']),sel=r['sel'],counts=[1,11,10,0])]))
