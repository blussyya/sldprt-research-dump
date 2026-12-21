from pathlib import Path
from collections import Counter
import json
import lzma
import sys

S=Path(sys.argv[1])
directory=json.load(open(sys.argv[2]))
def read(n,f):
    p=S/f'EXP{n}'/f
    return json.load(lzma.open(p) if p.suffix=='.xz' else open(p))
planes={r['h']:r for r in read(1945,'merged.json.xz')['perSource']}
cyl={r[0]:r for r in read(1950,'final.json')['files']}
rings=set(read(2160,'proof.json.xz')['sameStrictUseRingOnlyBodies'])
q=read(2088,'final.json')
r=read(2035,'proof.json')
controls={'4df87793':2088,'f8c2df35':2035}
assert '4df87793' in json.dumps(q) and 'f8c2df35' in json.dumps(r)
counts=Counter();proven={}
for entry in directory['rows']:
    h=entry['h']
    if entry['admittedInventory']:counts['anyPreviouslyAdmittedSource']+=1
    if entry['config'] is None or entry['nativeBodyCount']!=1 or entry['admittedInventory'] or entry['nativeFaceCount']<=0:continue
    counts['selectedOneBodyWithoutPriorCertificate']+=1
    p=planes.get(h)
    a=None
    if p and p['config']==entry['config']:
        a=p['count'].get('literal mismatch excludes',0)+p['count'].get('literal mismatch overlaps',0)
    b=cyl.get(h);c=None
    if b and b[2]==entry['config']:c=b[5]+b[6]
    if a:counts['literalPlaneWitness']+=1
    if c:counts['literalCylinderWitness']+=1
    if h in rings:counts['commonRingWitness']+=1
    explicit=controls.get(h[:8])
    if explicit:counts['otherBoundedWitness']+=1
    assert a or c or h in rings or explicit
    proven[h]=dict(config=entry['config'],faces=entry['nativeFaceCount'],
                   literalPlaneMisses=a,literalCylinderMisses=c,commonRingUse=h in rings,otherNativeProof=explicit)
assert directory['found']==1217 and not directory['noDirectory'] and len(directory['rows'])==27
assert len(proven)==19 and counts['literalPlaneWitness']==16
print(json.dumps(dict(counts=counts,selected=proven),sort_keys=True,separators=(',',':')))
