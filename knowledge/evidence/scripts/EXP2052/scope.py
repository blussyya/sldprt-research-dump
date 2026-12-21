from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
def load(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))
s=load(1976,'screen.json.xz')
targets=sorted((x for x in s if any('ellipse' in k for k in x['edge'])),key=lambda r:(sum(r['face'].values()),r['h']))
m=targets[0];h=m['h']
assert h.startswith('435cee96') and sum(m['face'].values())==9 and len(targets)==16
inventory=json.loads((p/'EXP2026/inventory.json').read_bytes())
assert all(r['fileSHA256']!=h for k in ('solids','sheets','additionalSourceCases') for r in inventory[k])
a=next(r for r in load(1448,'checked.json.xz')['rows'] if r['h']==h)
old=json.loads(lzma.decompress(b''.join(x.read_bytes()for x in sorted((p/'EXP1547').glob('proof.part??.xz')))))
r=[x for x in old if x['h']==h]
assert sorted(x['edge']for x in r)==[95,97]
assert all(not x['guardedOrthogonalFrame'] and x['depth']==0 for x in r)
print(json.dumps({'membership':a,'previous':r,'screen':m,'ellipseSourceCount':len(targets)}))
