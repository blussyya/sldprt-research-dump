from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
native=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
prior=json.load(lzma.open(p/'EXP1605/proof.json.xz'))
known={x['fileSHA256'] for x in json.loads((p/'EXP2006/inventory.json').read_text())['solids']}
by={r['h']:r for r in prior}
rows=[r for r in native if r['h'][:8] in ('4e46c737','254343d5')]
assert len(rows)==2
for r in rows:
    h=r['h'];q=by[h]
    assert r['group']=='net' and r['sel']['selected']==0 and r['native']['faces']==6
    assert q['status']==('exact bounded torus whole shell' if h in known else 'not a positive nonsingular torus frame with two rings')
    r['priorWholeStatus']=q['status']
print(json.dumps({'rows':rows}))
