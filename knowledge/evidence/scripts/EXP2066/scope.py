from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
allrows=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
by={r['h']:r for r in allrows}
prior=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1552').glob('proof.part*.xz')))))
groups={}
for row in prior:
    if row['h'].startswith('9cc04b03') and row.get('status')=='bound 3D B_CURVE':
        groups.setdefault(row['h'],[]).append(row)
h=min(groups,key=lambda key:by[key]['native']['faces'])
assert h=='9cc04b03f157dca4173ca9ba912169c37e09160d2578d190a726605c17718ead'
q=by[h]
assert q['native']['faces']==93 and q['native']['bodies']==1 and q['sel']['selected']==0
selected=groups[h]
assert len(selected)==120
for r in selected:
    assert {f['type'] for f in r['finiteIdentitySupports']}=={'PLANE','SWEPT_SURF'}
    assert r['depth']==0 and r['topology']=='two distinct vertices'
    assert next(f for f in r['finiteIdentitySupports'] if f['type']=='PLANE')['exact'] in (True,False)
print(json.dumps({'rows':[{**q,'prior':selected}]}))
