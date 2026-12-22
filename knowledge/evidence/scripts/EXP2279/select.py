from hashlib import sha256
from pathlib import Path
import json,sys
b=Path(sys.argv[1]).read_bytes()
assert sha256(b).hexdigest()=='c93743f217bf2648a31b18b128480d3c3969f34f0532412b282932b56044c26d'
P=json.loads(b)
assert [(r['h'][:8],r['edge']) for r in P]==[('073482d3',498),('073482d3',514),('0d68d32d',1164),('0d68d32d',1175)]
i=int(sys.argv[2])
assert i in (514,1164,1175)
r,=[r for r in P if r['edge']==i]
assert r['peer']['typedSPTrim'] and r['peer']['exactFaceChain'] and r['peer']['support']=='PLANE' and r['peer']['degree']==1
assert not r['peer']['periodic'] and not r['peer']['rational']
print(json.dumps([r],sort_keys=True,separators=(',',':')))
