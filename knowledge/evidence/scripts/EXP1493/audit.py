from collections import Counter
import json
from pathlib import Path
import sys

p=Path(sys.argv[1])
bind=json.loads((p/'binding.json').read_text())
assert len(bind)==len({(r['h'],r['edge']) for r in bind})==303
assert Counter((r['group'],r['config']) for r in bind)=={('original',0):127,('original',None):120,('net',0):56}
assert sum(r['old'] for r in bind)==226 and not any(r['wrapped'] for r in bind)
bad=[r for r in bind if r.get('reason')]
assert {r['edge'] for r in bad}=={6010,6067}
assert all(r['limitTypes']==['H','H'] and r['reason']=='no native vertex pair' for r in bad)
new={(r['h'],r['edge']) for r in bind if not r['old'] and not r.get('reason')}
assert len(new)==75
def read(s):
    return {(q['h'],q['edge']):q for q in map(json.loads,(p/s).read_text().splitlines())}
pa=read('new-parallel-70.ndjson');pe=read('new-perpendicular-60.ndjson');me=read('new-meridian-55.ndjson')
assert new==pa.keys()==pe.keys()==me.keys()
parallel={k for k,r in pa.items() if r['status']=='certified'}
perpendicular={k for k,r in pe.items() if r['status']=='certified prefix'}
meridian={k for k,r in me.items() if r['status']=='certified meridian graph'}
close={k for k in meridian if max(me[k]['startVertexDistanceMetresUpper'],me[k]['endVertexDistanceMetresUpper']) <= 1e-9}
assert len(parallel)==16 and len(perpendicular)==2 and len(meridian)==4 and len(close)==2
assert len(parallel|perpendicular|meridian)==22
assert sum(not pa[k]['shortest'] for k in parallel)==8
assert sum(pa[k]['chartInteriorUsed'] for k in parallel)==128
assert len([x for x in bind if not x['old'] and x['group']=='original'])==77
assert read('new-meridian-repeat-75.ndjson')=={k:me[k] for k in meridian}
rev=read('new-meridian-reverse-55.ndjson')
assert rev.keys()==meridian and all(r['status']=='simple root chain stops' for r in rev.values())
print('303 selected intersections; 18 new finite 1 nm matches, two full chains over the gate, two prefixes.')
