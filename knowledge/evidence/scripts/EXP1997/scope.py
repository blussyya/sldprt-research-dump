from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
rows=json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows']
bands=json.loads(lzma.decompress(b''.join(x.read_bytes() for x in sorted((p/'EXP1581').glob('proof.part*.xz')))))
q,=[x for x in rows if x['h']=='ffcaaf3932fc6eebbb6f6e39ec8dcea6ebcabfe1cfb598f5faee239c8ab5c41a']
r,=[x for x in bands if x['h']==q['h']]
assert q['group']=='net' and q['code']==9000 and q['sel']['selected']==0
assert q['native']['faces']==20 and q['native']['vertices']==24 and q['native']['edges']==44
assert len(r['wallTypes'])==4 and set(r['wallTypes'])=={'cylinder'}
assert all(x['role']=='plane' for x in r['fail'])
print(json.dumps({'rows':[{**q,'priorBandRefusals':r['fail']}]}))
