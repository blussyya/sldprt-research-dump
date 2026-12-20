"""Find held-out checked type-83 names with the same complete short prefix."""
import base64
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

S=Path(sys.argv[1])
sys.path[:0]=[str(S/'EXP567')]
from standalone_topology_prefixes import component,prefix

references=defaultdict(list)
for h,i,p,t,n,w,_ in json.load(lzma.open(S/'EXP1160/net-copied-native-words.json.xz')):
    if (t,n)==(83,3):
        references[h,i].append((p,t,w))

U=struct.Struct('<I')
H=struct.Struct('<H')
out=[]
stats=Counter()
for l in sys.stdin:
    h,i,c,v,_=json.loads(l)
    if c!=9000:continue
    stats['code9000RF']+=1
    b=base64.b64decode(v)
    for p,t,w in references.get((h[:8],i),[]):
        a=p+12
        z=a+126
        stats['verifiedType83']+=1
        if z+86>len(b):
            continue
        short=lambda q:0x8000<=H.unpack_from(b,q)[0]<0xffff
        if any(b[a:a+12]) or not (short(a+12) and short(a+14) and short(z-2)):continue
        if b[a+14:a+23]!=b[z:z+9] or H.unpack_from(b,z+2)[0]!=2:continue
        if any(b[a+31:a+60]) or any(b[a+64:z-2]):continue
        if not prefix(b,z+48) or component(b,z+48,43)!=z+2:continue
        atom=U.unpack_from(b,z+9)[0]
        if atom==0 or [U.unpack_from(b,x)[0] for x in (a+23,a+27,z+13)]!=[atom]*3:continue
        out.append(dict(file=h,stream=i,code=c,start=a,end=z,offsets=[23,27,60],names=[[p-16,t,w]]))
        stats['sameFrame']+=1
print(json.dumps(dict(counts=stats,rows=sorted(out,key=lambda r:(r['file'],r['stream'],r['start']))),
                 sort_keys=True,separators=(',',':')))
