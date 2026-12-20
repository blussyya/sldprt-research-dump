"""Propose unit directions and their separately verified length fields."""
import json
from pathlib import Path
import sys

proof,scope=map(Path,sys.argv[1:])
keys={(h,i,c,a,z) for x in json.loads(scope.read_text()) for h,i,c,a,z in x['rows']}
R={}
for q in json.loads(proof.read_text())['rows']:
    m=q['magnitudeWitness']
    if q['test']['normal']>1e-9 or m['scaleErrorMetres'][0]>1e-9 or any(x>1e-9 for x in q['possibleMagnitudeErrors']):
        continue
    assert not any(m['shiftedLengthControls'])
    assert all(v is None or v>1e-9 for k,v in q['test'].items() if k.startswith('shift'))
    h,i,c,a,z,p=(q[k] for k in ('file','stream','code','start','end','at'))
    a0=[[p,p+24,'angularTail.firstRayUnitDirectionF64'],
        [p+24,p+48,'angularTail.secondRayUnitDirectionF64'],
        [p+56,p+64,'angularTail.firstRayLengthMetresF64'],
        [p+72,p+80,'angularTail.secondRayLengthMetresF64']]
    assert (h,i,c,a,z) in keys and all(a<=x<y<=z for x,y,_ in a0)
    R.setdefault((h,i,c),[]).extend(a0)
print(json.dumps([[*k,sorted(v)]for k,v in sorted(R.items())],separators=(',',':')))
