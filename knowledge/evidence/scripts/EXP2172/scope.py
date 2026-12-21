from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
old=json.loads((S/'EXP2082/inventory.json').read_text())
excluded={r['fileSHA256']for k in ('solids','sheets','additionalSourceCases')for r in old[k]}
rows=[]
for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']:
    n=r.get('explicit') or {}
    if not (r['h'] not in excluded and r['sel'].get('selected') is not None and
            n.get('bodies')==1 and 4<=n['faces']<=48 and 2<=n['vertices']<=120 and
            r.get('primaryFaces')==n['faces'] and not n.get('errors')):
        continue
    rows.append(dict(h=r['h'],group=r['group'],code=int(r['code']),sel=r['sel'],
                     counts=[n[k] for k in ('bodies','faces','edges','vertices')]))
print(json.dumps(rows,sort_keys=True,separators=(',',':')))
