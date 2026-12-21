from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
native=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
band=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1581').glob('proof.part*.xz')))))
q,=[r for r in native if r['h'].startswith('70942742')]
proof,=[r for r in band if r['h']==q['h']]
assert q['group']=='net' and q['code']==13000 and q['sel']['selected']==0
assert q['native']['vertices']==0 and q['native']['faces']==11 and q['native']['edges']==12
assert len(proof['pass'])==9 and len(proof['wallTypes'])==6 and set(proof['wallTypes'])=={'cylinder'}
assert len(proof['fail'])==2 and all(r['role']=='plane' for r in proof['fail'])
print(json.dumps({'rows':[{**q,'priorBandRefusals':proof['fail']}]}))
