from pathlib import Path
import json, lzma, sys

p = Path(sys.argv[1])
selected = json.load(lzma.open(p / 'EXP1448/checked.json.xz'))['rows']
paths = sorted((p / 'EXP1581').glob('proof.part*.xz'))
bands = {r['h']: r for r in json.loads(lzma.decompress(b''.join(x.read_bytes() for x in paths)))}
inventory = json.loads((p / 'EXP1965/inventory.json').read_text())
old = {r['fileSHA256'] for k in ('solids', 'sheets') for r in inventory[k]}
out = []
for r in selected:
    h = r['h']
    b = bands.get(h)
    if not b or h in old or r['group'] != 'net' or r['sel']['selected'] != 0 or r['localKeptFaces']:
        continue
    n = len(b['wallTypes'])
    if not 3 <= n <= 12 or set(b['wallTypes']) != {'cylinder'} or b['faces'] != n + 2:
        continue
    g = r['native']
    if g['vertices'] != 0 or g['edges'] != 2*n or g['bodies'] != 1:
        continue
    out.append({**r, 'wallCount': n, 'priorBandRefusals': b['fail']})
assert [r['h'][:8] for r in out] == ['23e429a7', '495c9dda', '76b42426']
print(json.dumps({'rows': out}))
