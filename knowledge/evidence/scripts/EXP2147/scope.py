from pathlib import Path
import json
import lzma
import sys
S=Path(sys.argv[1])
read=lambda n,k:json.loads((S/('EXP'+str(n))/k).read_text())
xz=lambda n,k:json.loads(lzma.open(S/('EXP'+str(n))/k).read())
accepted=read(2082,'inventory.json')
seen={r['fileSHA256'] for k in ('solids','sheets','additionalSourceCases') for r in accepted[k]}
plane={r['h']:r['count'] for r in xz(1945,'merged.json.xz')['perSource']}
cyl={r[0]:r[4:7] for r in read(1950,'final.json')['files']}
rows=[]
for r in xz(1448,'checked.json.xz')['rows']:
    n=r.get('explicit') or {}
    if r['h'] in seen or r['sel'].get('selected') is None or n.get('bodies')!=1 or not 4<=n['faces']<=18:continue
    if r.get('primaryFaces')!=n['faces'] or n.get('errors'):continue
    a=plane.get(r['h'],{});b=cyl.get(r['h'],(0,0,0))
    if a.get('literal mismatch excludes',0) or a.get('literal mismatch overlaps',0) or b[1] or b[2]:continue
    rows.append(dict(h=r['h'],group=r['group'],code=int(r['code']),sel=r['sel'],
                     counts=[n[k] for k in ('bodies','faces','edges','vertices')],
                     previouslyExactPlaneUses=a.get('literal exact control',0),previouslyExactCylinderUses=b[0]))
assert len(rows)==121
print(json.dumps(rows,sort_keys=True,separators=(',',':')))
