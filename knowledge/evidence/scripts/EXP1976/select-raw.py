from pathlib import Path
import json,lzma,sys

p=Path(sys.argv[1])
base=json.load(open(sys.argv[2]))
screen=json.load(open(sys.argv[3]))
assert len({x['h'] for x in screen})==len(base['rows'])==501
assert sum(len(r['bodies']) for r in screen)==508
assert all(a[1]=='solid' for r in screen for a in r['bodies'])
assert sum(r['nativeBCurveRecords'] for r in screen)==180
assert sum(r['nativeBSurfaceRecords'] for r in screen)==1
want={r['h'] for r in screen if r['nativeBCurveRecords'] or r['nativeBSurfaceRecords']}
base['rows']=[r for r in base['rows'] if r['h'] in want]
assert len(base['rows'])==23
whole=json.load(lzma.open(p/'EXP1448/checked.json.xz'))
control,=[r for r in whole['rows'] if r['h']=='64a4891e20149482b78967a6c96c47057069efbca2379633bc4d88fea5b071b2']
assert control['native']['faces']==246 and control['group']=='net'
proof=json.load(lzma.open(p/'EXP1561/proof.json.xz'))['rows']
assert sum(r['h']==control['h'] and (r['endpointsUnique'] or r.get('uniqueByCommonRoots')) for r in proof)==87
base['rows'].append(control)
print(json.dumps(base))
