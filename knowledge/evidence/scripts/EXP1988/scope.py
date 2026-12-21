from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
allrows=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
by={r['h']:r for r in allrows}
prior=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1552').glob('proof.part*.xz')))))
groups={}
for row in prior:
    if row['group']=='net' and row.get('status')=='bound 3D B_CURVE':
        groups.setdefault(row['h'],[]).append(row)
ranked=sorted(groups,key=lambda key:by[key]['native']['faces'])
assert ranked[0].startswith('84db554a')
h=ranked[1]
assert h=='bca408d690935e4bb2d339fbe61db9accec6013f3faa2a2036d44d2da6f143f3'
q=by[h]
assert q['native']['faces']==167 and q['native']['bodies']==1 and q['sel']['selected']==0
selected=groups[h]
assert len(selected)==72
for r in selected:
    assert {f['type'] for f in r['finiteIdentitySupports']}=={'PLANE','SWEPT_SURF'}
    assert r['depth']==0 and r['topology']=='two distinct vertices'
    assert next(f for f in r['finiteIdentitySupports'] if f['type']=='PLANE')['exact'] is True
print(json.dumps({'rows':[{**q,'prior':selected}]}))
