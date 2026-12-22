import json,sys
from pathlib import Path

d=Path(sys.argv[1])
o=json.loads((d/'original.json').read_bytes())
n=json.loads((d/'net.json').read_bytes())
assert len(o['rows'])==11 and o['acceptedFiles']==7 and len(n['rows'])==415 and n['acceptedFiles']==56
assert n['counts']['sameOriginalRightDistance']==0
P=[]
for x in o['rows']:
    assert x['originalRightIndex'] and not (x['rightShiftHits'] or x['leftShiftHits'])
    h,i,a,z,p,q=[x[k] for k in ('h','i','a','z','q','end')]
    assert 0<=a<p<q<z and q-p==4 and p-a in (106,110)
    P.append([h,i,p,q,'parameterDisplayTail.followingEmptyCountedCString','outside',a,z,x['streamSHA256']])
print(json.dumps(sorted(P),separators=(',',':')))
