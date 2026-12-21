from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,math,struct,sys

s,mode,scope=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
g=defaultdict(dict)
for h,i,c,a,*z in json.loads(scope.read_bytes())['rows']:
    g[h].setdefault(i,[]).append((c,a,*z))
pins={(q[0],q[1],q[2]+4*q[4]):q for q in json.load(lzma.open(s/f'EXP1160/{mode}-copied-native-words.json.xz')) if q[4]==3}
forms={308:52,480:220,364:104,488:84,344:84,310:84,309:84}
M=struct.pack('<4d',-1,1,1,-1)
R=bytes.fromhex('fffeff')
C=Counter(); out=[]
def right(b,z):
    if z+6>=len(b)or not all(0x8000<=struct.unpack_from('<H',b,p)[0]<0xffff for p in (z-2,z))or not b.startswith(R,z+2):
        return False
    k=b[z+5];x=b[z+6:z+6+2*k]
    if not 0<k<255 or len(x)!=2*k:return False
    try:
        return all(z.isprintable()for z in x.decode('utf-16le'))
    except UnicodeDecodeError:
        return False

for l in sys.stdin:
    h,c,ss=json.loads(l); w=g.pop(h)
    for i,n,raw in ss:
        if i not in w:continue
        b=b64decode(raw); dg=sha256(b).hexdigest(); cfg=int(n.split('Config-')[-1].split('-')[0])
        for cp,a,*z0 in w.pop(i):
            assert cp is None or c==cp
            pin=pins[h[:8],i,a];p=pin[2]
            assert list(struct.unpack_from('<3i',b,p))==pin[5]
            C['checkedLeft']+=1
            for z in (z0 or [a+d for d in forms]):
                if not right(b,z):continue
                C['rightCountedName']+=1
                dw=z-a
                if dw not in forms:continue
                ds=forms[dw]
                if not b.startswith(M,a+ds):continue
                C['poseMarker']+=1
                t=a+ds+32
                v=struct.unpack_from('<6d',b,t)
                if not all(math.isfinite(x)and abs(x)<100 for x in v) or not math.hypot(*v[:3])>1e-8 or not abs(math.hypot(*v[3:])-1)<1e-12:
                    continue
                sr=[j for j in (-4,-2,2,4) if right(b,z+j)]
                sm=[j for j in (-4,-2,2,4) if b.startswith(M,a+ds+j)]
                if sr or sm:
                    C['shiftedGuard']+=1
                    continue
                C['framed']+=1
                out.append([h,i,c,cfg,a,z,t,dg,p,pin[3]])
    assert not w
assert not g
print(json.dumps(dict(counts=C,rows=sorted(out)),sort_keys=True,separators=(',',':')))
