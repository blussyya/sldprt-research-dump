from base64 import b64decode
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json,lzma,sys

s,mode,scope=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
pins={(q[0],q[1],q[2]+4*q[4]):q for q in json.load(lzma.open(s/f'EXP1160/{mode}-copied-native-words.json.xz')) if q[4]==3}
g=defaultdict(dict)
for h,i,c,a,*z in json.loads(scope.read_bytes())['rows']:
    g[h].setdefault(i,[]).append((c,a,*z))
P=defaultdict(list)
if mode=='original':
    for h,i,r in json.load(lzma.open(s/'EXP567/original-ranges.json.xz')):
        if h.startswith('118a3cb0') and len(r)==14:
            start=r[0][0]
            assert r[7][1]==start+40 and r[8][0]==start+40
            P[h[:8],i].append(start)
else:
    # An independently checked compact native name starts 40 bytes after the
    # candidate source header. Its saved suffix starts another 16 bytes on.
    for h,i,p,t,w,values,_ in json.load(lzma.open(s/'EXP1160/net-copied-native-words.json.xz')):
        if p>=56:P[h,i].append((p-56,w,values))
mark=bytes.fromhex('7dc39425ad49b254')*2
def head(b,a):
    if a<0 or a+40>len(b):return None
    if b[a+22:a+38]!=mark or b[a+38:a+40]!=bytes(2):return None
    tag,x,y,k,t,u=unpack_from('<H5I',b,a)
    if 0x8000<=tag<0xffff and (x,y)in((1,0),(0xffffffff,0xffffffff)) and 1<=k<=4096:
        return (tag,x,y,k,t,u)
rows=[]; summary=Counter()
for line in sys.stdin:
    h,c,X=json.loads(line);pre=g.pop(h); stem=h[:8]
    for i,n,raw in X:
        if i not in pre:continue
        b=b64decode(raw); dig=sha256(b).hexdigest()
        for saved,a,*z0 in pre.pop(i):
            assert saved is None or c==saved
            pin=pins[stem,i,a];p=pin[2]
            assert p+12==a and list(unpack_from('<3i',b,p))==pin[5]
            summary['typedLeft']+=1
            for z in (z0 or [a+224,a+232]):
                if head(b,z) is None:continue
                summary['outerFence']+=1
                u=a+4; hd=head(b,u)
                if hd is None:continue
                summary['nestedFence']+=1
                hh,_,__,k,t,tail=hd
                found=[]
                s0=[0,0,0,0]; t0=[0,0,0,0]
                for witness in sorted(P[stem,i]):
                    if mode=='net':
                        w,n,values=witness
                        if w+56+4*n>len(b) or list(unpack_from('<'+'i'*n,b,w+56))!=values:continue
                    else:w=witness
                    if a<=w<z or head(b,w) is None:continue
                    if b[w:w+40]==b[u:u+40]:found.append(w)
                    for j,d in enumerate((-4,-2,2,4)):
                        if w+d>=0 and b[w+d:w+d+40]==b[u:u+40]:s0[j]+=1
                        if u+d>=0 and b[w:w+40]==b[u+d:u+d+40]:t0[j]+=1
                summary['fullCopies']+=bool(found)
                summary['earlierCopies']+=bool(found and found[0]<u)
                summary['matches']+=len(found)
                assert not any(s0+t0)
                rows.append([h,i,c,a,z,u,dig,k,t,tail,found,s0,t0])
    assert not pre
assert not g
print(json.dumps(dict(counts=summary,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
