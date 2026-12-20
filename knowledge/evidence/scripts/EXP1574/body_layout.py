"""Read counted recent body-component runs before the saved release field."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import sys

S=Path(sys.argv[2])
W=defaultdict(list)
if sys.argv[1]!='net':
    for h,c,i,a,z in json.load(open(sys.argv[1]))['rows']:W[h].append((c,i,a,z))
D={(h,i,p+4*n):(t,n,fs) for h,i,p,t,n,kw,fs in json.load(lzma.open(S/'EXP1160/original-copied-native-words.json.xz'))}
F=b'\xff'*16
C=Counter()
proof=[]
H=lambda b,p:struct.unpack_from('<H',b,p)[0]
U=lambda b,p:struct.unpack_from('<I',b,p)[0]
short=lambda w:0x8000<=w<65535
def cell(b,p,w):
    if p<0 or p+w>len(b):return
    o,i=H(b,p),H(b,p+2)
    if not (short(o) and short(i) and b[p+4:p+11]==b'\x02'+bytes(6)
            and b[p+15:p+47]==bytes(32) and b[p+47:p+63]==F
            and b[p+w-62:p+w]==bytes(62)):return
    k=U(b,p+11)
    sl=H(b,p+w-64)
    if 0<k<65536 and 0<sl<32768:return o,i,k,sl

for l in sys.stdin:
    h,c,rr=json.loads(l)
    if sys.argv[1]!='net' and h not in W:continue
    by={i:(n,base64.b64decode(b)) for i,n,b in rr if n.endswith('-ResolvedFeatures')}
    source=[(c,i,0,len(b))for i,(n,b) in by.items()] if sys.argv[1]=='net' else W.pop(h)
    for cc,i,a,z in source:
        assert cc==c
        n,b=by[i]
        cfg=int(re.search(r'Config-(\d+)',n)[1])
        C['windows']+=1
        results=[]
        for m in re.finditer(re.escape(F),b[a:z]):
            p=a+m.start()-47
            if p-4<a:continue
            if sys.argv[1]=='net' and m.start()>=z-80:continue
            count=H(b,p-2)
            if not 2<=count<=99 or not short(H(b,p-4)):continue
            for width in (144,148):
                end=p+count*width
                if end>z:continue
                rows=[cell(b,j,width) for j in range(p,end,width)]
                if not all(rows):continue
                first=rows[0]
                if any(r[:3]!=first[:3] or r[3]!=first[3]-9*k for k,r in enumerate(rows)):continue
                if cell(b,end,width) and cell(b,end,width)[:3]==first[:3]:continue
                sh=sum(cell(b,p+d,width) is not None for d in (-4,-2,2,4))
                assert not sh
                left=D.get((h[:8],i,a))
                owner=U(b,a-8-4*left[1]) if left else None
                results.append(dict(h=h,c=c,i=i,cfg=cfg,left=a if sys.argv[1]!='net' else None,stop=z if sys.argv[1]!='net' else None,
                                    countAt=p-2,count=count,start=p,end=end,width=width,key=first[2],
                                    slotStart=first[3],shifted=sh,digest=hashlib.sha256(b).hexdigest(),
                                    owner=owner,nativeRef=left[2] if left else None))
        C['runs']+=len(results)
        proof.extend(results)
assert not W
print(json.dumps(dict(counts=C,rows=sorted(proof,key=lambda r:(r['h'],r['i'],r['start']))),sort_keys=True,separators=(',',':')))
