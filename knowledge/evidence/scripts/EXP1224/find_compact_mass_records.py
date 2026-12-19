"""Find a CMgr mass core without requiring the later identity matrix."""
from collections import Counter,defaultdict
from pathlib import Path
from math import isfinite
import json,lzma,re,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/'EXP183'))
from arrays import inputs
EMPTY=bytes.fromhex("fffeff00")
I=struct.pack('<9d',1,0,0,0,1,0,0,0,1)
source=Path(sys.argv[3])
data=json.loads(lzma.decompress(source.read_bytes()))
G=defaultdict(list)
for h,i,c,cfg,order,ap,_,clock,*_ in data:
 G[h,i].append((c,cfg,order,ap-43,clock+10))
C=Counter();T=defaultdict(Counter);O=[]; shape=[]
for f in inputs(*map(Path,sys.argv[1:3])):
 h,c=f['sha'],f['version']
 if not any(k[0]==h[:8] for k in G):continue
 for s in f['streams']:
  b=s['data'];i=s['id']
  for code,cfg,ord0,appearance,a in G.pop((h[:8],i),[]):
   assert c==code
   D=T[c];D['rows']+=1
   possible=[p for p in (a,a+8)if b[p:p+8]==EMPTY+b'\xff'*4 and b.startswith(EMPTY,p+12)]
   if len(possible)!=1:continue
   q=possible[0];D['uniquePrefix']+=1
   x=q+28
   if x+248>len(b):continue
   v=struct.unpack_from('<12d',b,x)
   if not all(isfinite(w)for w in v):continue
   nonzero=min(v[3:6])>0
   id0=b[x+176:x+248]==I
   D['matrix176']+=id0
   D['positive']+=nonzero
   if nonzero:
    for d in (0,-4,-2,2,4):
     p=x+d
     O.append(dict(file=h,config=cfg,code=c,stream=i,at=p,end=p+96,copyAt=-1,
                   shift=d,identity=id0,afterClock=q-a,afterAppearance=x-appearance))
   if c<=4700:
    mats=[k-x for k in range(x+96,x+260-72) if b[k:k+72]==I]
    words=[struct.unpack_from('<I',b,q+j)[0]for j in (8,16,20,24)]
    shape.append(dict(file=h[:8],config=cfg,code=c,i=i,a=x,q=q,matrices=mats,words=words,positive=nonzero))
assert not G
C.update(sum(T.values(),Counter()))
print(C)
for k,v in sorted(T.items()):print(k,v)
Path(sys.argv[4]).write_text(json.dumps(dict(counts=C,rows=O,byCode=T,oldShape=shape),sort_keys=True,separators=(',',':'))+'\n')
