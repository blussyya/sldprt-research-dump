"""Find independently held-out width-332 frames using the explicit marker and checked name fences."""
import base64,json,math,struct,sys
from hashlib import sha256
from pathlib import Path
from collections import Counter

S=Path(sys.argv[1])
d=dict(struct=struct,math=math)
s=(S/'EXP1921/pose.py').read_text()
exec(s[s.index('def u16('):s.index('for line in sys.stdin:')],d)
left,right=d['left'],d['right']
marker=struct.pack('<4d',-1,1,1,-1)
C=Counter()
rows=[]
for line in sys.stdin:
    h,c,rr=json.loads(line)
    for i,n,v in rr:
        if not n.endswith('ResolvedFeatures'):continue
        b=base64.b64decode(v)
        C['streams']+=1
        p=-1
        while (p:=b.find(marker,p+1))>=0:
            a=p-72;z=a+332
            C['marker sightings']+=1
            l=left(b,a)
            if not l or z>=len(b) or not right(b,z):continue
            v=struct.unpack_from('<6d',b,a+104)
            if not (all(x==0 or 1e-30<=abs(x)<100 for x in v) and any(v[:3]) and abs(math.hypot(*v[3:])-1)<1e-12):continue
            vals=[t for t in (-4,-2,2,4) if b[p+t:p+t+32]==marker or right(b,z+t)]
            rows.append(dict(file=h,stream=i,code=c,gap=[a,z],poseAt=a+104,feature=l[0],stamp=l[1],rfSHA256=sha256(b).hexdigest(),
                             shift=vals))
            C['guard passed']+=1
print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['poseAt']))),sort_keys=True,separators=(',',':')))
