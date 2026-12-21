from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
v=json.load(lzma.open(p/'EXP1448/checked.json.xz'))
inventory=json.loads((p/'EXP1971/inventory.json').read_text())
old={r['fileSHA256'] for k in ('solids','sheets') for r in inventory[k]}
v['rows']=[r for r in v['rows'] if r['group']=='net' and r['h'] not in old
    and r['sel']['selected'] is not None and 0<r.get('native',{}).get('faces',0)<=24
    and r.get('localKeptFaces',0)==0 and r.get('primaryFaces')==r['native']['faces']]
print(json.dumps(v))
