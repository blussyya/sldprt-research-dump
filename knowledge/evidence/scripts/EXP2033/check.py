from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
import json
import lzma
from pathlib import Path
from struct import unpack_from
import sys

s,mode,scope=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
pins={(q[0][:8],q[1],q[2]+4*q[4]):q for q in json.load(lzma.open(s/f'EXP1160/{mode}-copied-native-words.json.xz')) if q[4]==3}
g=defaultdict(dict)
for r in json.loads(scope.read_bytes())['rows']:
    h,i=r[:2]
    g[h].setdefault(i,[]).append(r[2:])
C=Counter(); rows=[]; rejected=[]
mark=bytes.fromhex('7dc39425ad49b254')*2
widths=(4,8,10,14,16,24,28,32,44,46,50,54,58,62,70,74,82,88,92,224,232)
def right(b,z):
    if z<0 or z+40>len(b) or b[z+22:z+38]!=mark or b[z+38:z+40]!=b'\0\0':
        return False
    tag,f0,f1,n=unpack_from('<HIII',b,z)
    return 0x8000<=tag<0xffff and (f0,f1) in ((1,0),(0xffffffff,0xffffffff)) and 1<=n<=4096
for stream in sys.stdin:
    h,cv,ss=json.loads(stream); k=h[:8]; wanted=g.pop(h)
    for i,name,data in ss:
        b=b64decode(data)
        if i not in wanted:continue
        assert name.endswith('-ResolvedFeatures')
        digest=sha256(b).hexdigest()
        for spec in wanted.pop(i):
            c,a,*x=spec
            assert c is None or c==cv
            C['typedLeft']+=1
            q=pins[k,i,a];p=q[2]
            assert p+12==a and list(unpack_from('<3i',b,p))==q[5]
            tag,ctx,fr,d,owner,stamp=unpack_from('<4H2I',b,p-16)
            assert 0x8000<=tag<0xffff and ctx<0x7fff and 0x8000<=fr<0xffff and 0<d<0x7fff
            candidates=[x[0]] if x else [a+dx for dx in widths]
            options=[z for z in candidates if right(b,z)]
            if len(options)!=1:
                C['ambiguous' if options else 'noFence']+=1
                if x:rejected.append([h,i,cv,a,*x,len(options)])
                continue
            z,=options
            checked=b[z-4:z]==bytes(4)
            diffs=[n for n in (-4,-2,2,4)if right(b,z+n)]
            assert not diffs
            C['exactFence']+=1
            C['zeroAtFence']+=checked
            C['nonzeroAtFence']+=not checked
            C['precedingZeroEight']+=z-a>=8 and b[z-8:z]==bytes(8)
            C['shiftedZeroBytes']+=sum(z-4+n>=a and b[z-4+n:z+n]==bytes(4) for n in (-4,-2,2,4))
            rows.append([h,i,cv,a,z,digest,checked,q[3]])
    assert not wanted
assert not g
d=dict(counts=C,rows=sorted(rows),rejected=sorted(rejected))
print(json.dumps(d,separators=(',',':'),sort_keys=True))
