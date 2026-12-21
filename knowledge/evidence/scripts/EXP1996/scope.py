from hashlib import sha256
from pathlib import Path
import json,sys

b=Path(sys.argv[1]).read_bytes()
assert sha256(b).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
q=[(h,c,i,a,z)for h,i,c,a,z,l,r,n in json.loads(b)['rows']
   if (l,r)==('copiedNamingLink.savedSecond','facePlanePose.declaration')]
assert len(q)==57 and len({h for h,*_ in q})==53 and sum(z-a for h,c,i,a,z in q)==26320
print(json.dumps(dict(rows=q),separators=(',',':')))
