"""Map the selected plane ID, origin, rotation and translation."""
import json
from pathlib import Path
import sys

proof,scope=map(Path,sys.argv[1:])
allowed={(h,i,c,a,z)for row in json.loads(scope.read_text()) for h,i,c,a,z in row['rows']}
Q={}
for r in json.loads(proof.read_text())['rows']:
    if (not r.get('sameIdLW') or any(r['componentResiduals']) or any(r['namedFootprintShift'])
            or any(r['otherPlaneAliases']) or any(r['shiftedSelectorMatch'])):
        continue
    h,i,c,a,z=(r[k] for k in ('file','index','code','start','end'))
    v,s,o,p,t=r['offsets']
    spans=[[v,v+4,'scopedRefPlane.lwPlaneId'],
           [o,o+24,'scopedRefPlane.originMetresF64'],
           [p,p+72,'scopedRefPlane.rotationF64'],
           [t,t+24,'scopedRefPlane.translationMetresF64']]
    assert (h,i,c,a,z) in allowed and all(a<=x<y<=z for x,y,_ in spans)
    Q.setdefault((h,i,c),[]).extend(spans)
print(json.dumps([[*k,sorted(v)]for k,v in sorted(Q.items())],separators=(',',':')))
