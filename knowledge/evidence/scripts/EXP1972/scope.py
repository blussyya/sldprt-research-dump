from pathlib import Path
import json, lzma, sys

p=Path(sys.argv[1])
selected=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
bands={r['h']:r for r in json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1581').glob('proof.part*.xz')))))}
known={r['fileSHA256'] for r in json.loads((p/'EXP1965/inventory.json').read_text())['solids']}
out=[]
for r in selected:
    h=r['h']; b=bands.get(h)
    if r['group']!='net' or not b or b['faces']>6 or 'cone' not in b['wallTypes'] or b['faces']-len(b['wallTypes'])!=2:
        continue
    fs=b['fail']
    if not fs and (b['meridian'] or {}).get('status')=='exact stepped meridian':
        assert h in known
        tier='published positive control'
    elif len(fs)==1 and fs[0]['role']=='cone' and fs[0]['reason']=='literal cone equation disagrees':
        assert h not in known
        tier='one previously refused cone'
    else:
        continue
    assert r['sel']['selected']==0 and r['native']['vertices']==0 and r['native']['bodies']==1
    out.append({**r,'tier':tier,'priorBandRefusals':fs})
assert [r['h'][:8] for r in out]==['349502c8','61090133','6c54cc45','94da00f0','e6b41b56']
print(json.dumps({'rows':out}))
