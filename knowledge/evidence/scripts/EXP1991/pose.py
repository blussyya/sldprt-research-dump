"""Probe width-332 and width-608 candidates, separate from EXP1921 width 348."""
import base64,json,math,struct,sys
from hashlib import sha256
from pathlib import Path

S=Path(sys.argv[1])
q={}
for line in open(sys.argv[2]):
    h,c,rr=json.loads(line)
    for i,n,v in rr:
        if n.endswith('ResolvedFeatures'):q[h,c,i]=base64.b64decode(v)
sc=json.loads(Path(sys.argv[3]).read_bytes())['rows']
d=dict(struct=struct,math=math)
s=(S/'EXP1921/pose.py').read_text()
exec(s[s.index('def u16('):s.index('for line in sys.stdin:')],d)
left,right=d['left'],d['right']
L=struct.pack('<4d',-1,1,1,-1)
Z=struct.pack('<3i',-12345,-12345,-12345)
use=[]
controls=[]
for h,c,i,a,z in sc:
    b=q[h,c,i];w=z-a
    if w not in (166,332,504,608,111):continue
    leading,trailing=left(b,a),right(b,z)
    K=[]
    if w==332 and b[a+72:a+104]==L:K=[104]
    if w==608 and b[a+52:a+64]==b[a+468:a+480]==Z and b[a+116:a+164]==b[a+532:a+580]:K=[116,532]
    check=[]
    for p in K:
        v=struct.unpack_from('<6d',b,a+p)
        valid=all(x==0 or 1e-30<=abs(x)<100 for x in v) and any(v[:3]) and abs(math.hypot(*v[3:])-1)<1e-12
        shifted=[d for d in (-4,-2,2,4)
                 if (w==332 and b[a+p-32+d:a+p+d]==L) or right(b,z+d)]
        check.append([p,valid,shifted])
        if w==332:assert not shifted
        if valid and leading and trailing:
            use.append(dict(file=h,stream=i,code=c,gap=[a,z],poseAt=a+p,feature=leading[0],stamp=leading[1],rfSHA256=sha256(b).hexdigest()))
    controls.append([h,c,i,a,z,bool(leading),trailing,check])
print(json.dumps(dict(rows=use,checks=controls),sort_keys=True,separators=(',',':')))
