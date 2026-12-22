from hashlib import sha256
from pathlib import Path
import json,sys

p=Path(sys.argv[1])
assert sha256(p.read_bytes()).hexdigest()=='0bc8e12291e77001af743a7b1df0c1eb8b077150d9efaaea63e36044bdb3ffdc'
old={(x['h'],x['curve'],u['trim']):u for x in json.loads(p.read_bytes())['rows'] for u in x['uses'] if 'failedFaceSupport' in u}
r=json.load(sys.stdin);probes=[]
for x in r:
    for u in x['uses']:
        v=u.pop('share',None)
        if v is None:continue
        base=old.pop((x['h'],x['curve'],u['trim']))
        assert u==base and v['consumer']['id']==u['failedFaceSupport']['observedFACE']
        assert v['declaredOwner']['id']==u['failedFaceSupport']['supportOwner']
        probes.append(dict(h=x['h'],code=x['code'],cfg=x['cfg'],expanded=x['expanded'],
                     curve=x['curve'],sp=x['sp'],surface=x['surface'],supportType=x['supportType'],
                     trim=u['trim'],edge=u['edge'],diagnostic=v))
assert not old and len(probes)==11
Path(sys.argv[2]).write_text(json.dumps(probes,sort_keys=True,separators=(',',':'))+'\n')
print(json.dumps(r,separators=(',',':')))
