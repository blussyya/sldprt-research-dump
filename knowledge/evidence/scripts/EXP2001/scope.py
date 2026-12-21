from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1]); prior=json.load(lzma.open(p/'EXP1658/inventory.json.xz'))
selected=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
wanted=[r for r in prior if r['kind']=='sheet' and r['nativeFaceCount']==1 and r['faces'][0]['kind']=='CYLINDER'
        and len(r['faces'][0]['loops'])==1 and sorted(x[1] for x in r['faces'][0]['loops'][0][2])==['CIRCLE','CIRCLE','LINE','LINE']]
assert len(wanted)==13
hs={r['h'] for r in wanted}
rows=[r for r in selected if r['h'] in hs]
assert len(rows)==2 and {r['h'] for r in rows}==hs
for q in rows:q['sheets']=[r for r in wanted if r['h']==q['h']]
print(json.dumps({'rows':rows}))
