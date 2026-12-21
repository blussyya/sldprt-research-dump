from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
rows=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
bands=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1581').glob('proof.part*.xz')))))
q,=[x for x in rows if x['h']=='5a8321d39ac4b6dc30743c71978033350991b5852298b072229c36caa9582581']
r,=[x for x in bands if x['h']==q['h']]
assert q['group']=='net' and q['code']==10000 and q['sel']['selected']==0
assert q['native']['faces']==23 and q['native']['vertices']==8 and q['native']['edges']==38
assert len(r['wallTypes'])==13 and set(r['wallTypes'])=={'cylinder'}
assert all(x['role']=='plane' for x in r['fail'])
print(json.dumps({'rows':[{**q,'priorBandRefusals':r['fail']}]}))
