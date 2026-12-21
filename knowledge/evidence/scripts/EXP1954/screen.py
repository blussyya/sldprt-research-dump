from pathlib import Path
import json, lzma, sys
p=Path(sys.argv[1])
read=lambda a:json.load(lzma.open(a))
v=json.load(open(p/'EXP1928/inventory.json'))
taken={r['fileSHA256'] for k in ('solids','sheets') for r in v[k]}
p5={r['h']:r for r in read(sys.argv[2])['perSource']}
p9={r['h']:r for r in json.loads(lzma.decompress(b''.join(f.read_bytes() for f in sorted((p/'EXP1589').glob('proof.part*.xz')))))}
rows=[]
for r in read(p/'EXP1448/checked.json.xz')['rows']:
    h=r['h']; n=r.get('native') or {}
    if r['group']!='net' or h in taken or n.get('bodies')!=1 or not 3<=n['faces']<=12 or not r['primaryFaces'] or r['localKeptFaces'] or r['implicit']:
        continue
    a=p5[h]['count'];b=p9[h]['endpoints']
    if not a.get('literal exact control') or a.get('literal mismatch overlaps') or a.get('literal mismatch excludes') or b.get('off'):
        continue
    rows.append(r)
assert len(rows)==20
print(json.dumps({'rows':rows}))
