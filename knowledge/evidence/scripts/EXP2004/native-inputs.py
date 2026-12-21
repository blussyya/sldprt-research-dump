from pathlib import Path
from hashlib import sha256
import base64,json,struct,sys

wanted={}
for h,i,c,a,z,t,w,source,n,prior,*rest in json.loads(Path(sys.argv[1]).read_bytes())["rows"]:
    assert (t,w)==(74,1)
    wanted.setdefault((h,i),[]).append((c,a,z,source,rest[-2:]))
rows=[]
for line in sys.stdin:
    h,c,streams=json.loads(line)
    for i,n,text in streams:
        targets=wanted.pop((h,i),[])
        if not targets:continue
        b=base64.b64decode(text)
        dg=sha256(b).hexdigest()
        for code,a,z,source,(rawHash,prefixHash) in targets:
            assert code==c and a-16>=0 and b[source-16:source+4]==b[a-16:a+4]
            owner,stamp,value=struct.unpack_from("<IIi",b,a-8)
            rows.append(dict(h=h,i=i,code=c,a=a,z=z,source=source,rawHash=rawHash,prefixHash=prefixHash,rfSHA256=dg,
                             owner=owner,stamp=stamp,value=value))
assert not wanted
print(json.dumps(dict(rows=sorted(rows,key=lambda q:(q["h"],q["i"],q["a"]))),separators=(",",":")))
