from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import base64,gzip,json,lzma,struct,re,sys
P=Path(sys.argv[1])
sys.path.insert(0,str(P/"EXP301"))
from component_property_rows import COMPONENT,CURVATURE,prefix
indexed={(h,i):{r[0]for r in rows}for h,i,c,tag,a,end,n,rows in
         json.load(gzip.open(P/"EXP301/ranges.json.gz","rt")) if n}
proved={(h,i,a)for h,i,a,z,k in json.load(lzma.open(P/"EXP1645/proof.json.xz","rt"))["proposed"]
        if k=="componentProperties.nativeBodyAtomLE32"}
W=defaultdict(list)
for h,i,c,a,z,*_ in json.load(open(sys.argv[2]))["rows"]:
    W[h,i].append((a,z,c))
out=[]
for l in sys.stdin:
    h,c,ss=json.loads(l)
    for i,n,b in ss:
        if (h,i) not in W:continue
        B=base64.b64decode(b)
        cfg=int(re.search(r"Config-(\d+)$",n,re.I)[1])
        for a,z,code in W.pop((h,i)):
            assert c==code and struct.unpack_from("<I",B,z-4)[0]==1
            p=B.find(COMPONENT);e=B.find(CURVATURE,p+len(COMPONENT))
            assert p>=0 and z+8 in indexed[h,i] and prefix(B,z+8,e)
            assert (h[:8],i,z)in proved
            owner,stamp=struct.unpack_from("<II",B,a-8)
            atom,face=struct.unpack_from("<II",B,z)
            words=[struct.unpack_from("<I",B,a+v)[0]for v in (-4,-2,0,2,4,8,12,16)]
            triples=[list(struct.unpack_from("<3i",B,a+v))for v in (-4,-2,0,2,4)]
            near=[list(struct.unpack_from("<3i",B,a+v))for v in (4,8,12)]
            out.append(dict(h=h,c=c,i=i,cfg=cfg,a=a,z=z,fid=owner,stamp=stamp,words=words,triples=triples,near=near,atom=atom,face=face))
assert not W
print(json.dumps(dict(rows=sorted(out,key=lambda r:(r["h"],r["i"],r["a"]))),sort_keys=True,separators=(",",":")))
