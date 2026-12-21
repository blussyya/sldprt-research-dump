"""Build guarded input offsets for the independent Config-N class replay."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys

rows={(r[0],r[1]):r for r in json.load(open(sys.argv[1]))['rows']}
names=set()
bind={}
req=[]
for line in sys.stdin:
    h,code,X=json.loads(line)
    for i,n,raw in X:
        row=rows.pop((h,i),None)
        if row is None:continue
        b=b64decode(raw)
        assert sha256(b).hexdigest()==row[6] and code==row[2]
        u=row[5]
        fr,doc=struct.unpack_from('<2H',b,u+44)
        assert all(0x8000<=x<0xffff for x in (fr,doc))
        cfg=n.removesuffix('-ResolvedFeatures')
        names.update((n,cfg))
        assert str(i) not in bind
        bind[str(i)]=cfg
        req.append([h[:8],i,code,u+44,fr,doc,0])
assert not rows and len(req)==21
target=Path(sys.argv[2])
target.write_text(json.dumps(dict(names=sorted(names),bindings=bind)))
Path(str(target)+'.rows').write_text(json.dumps(sorted(req)))
