from collections import Counter,defaultdict
import gzip,json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,266)]
from arrays import inputs
from short_reference_prefixes import KEY

W=defaultdict(list);C=Counter()
for digest,stream,code,offsets,ids in json.load(gzip.open(sys.argv[3],'rt')):
 p=0
 for delta,identity in zip(offsets,ids):
  p+=delta
  W[digest,stream].append((p,identity,code))
def matches(b,z):
 if z<0 or z+40>len(b):return False
 t,u,v,k=struct.unpack_from('<HIII',b,z)
 return (0x8000<=t<0xffff and (u,v) in ((1,0),(0xffffffff,0xffffffff)) and
         1<=k<=4096 and b[z+22:z+38]==KEY and struct.unpack_from('<H',b,z+38)[0]==0)
R=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha']; c=f['version']
 for s in f['streams']:
  k=s['id'];b=s['data']
  for start,identity,code in W.pop((d,k),()):
   assert c==code
   C['checkedLinks']+=1
   a=start+12
   t,q,j,time=struct.unpack_from('<HHII',b,start)
   assert j==identity
   good=[z for z in (a+8,a+12,a+16,a+20) if matches(b,z)]
   if len(good)!=1:continue
   z=good[0]
   C['oneFollowingTopologyReference']+=1
   C['productsAtShift']+=sum(matches(b,z+delta) for delta in (-2,2))
   words=list(struct.unpack_from('<'+'H'*((z-a)//2),b,a))
   outer,ctx=struct.unpack_from('<HH',b,a-16)
   R.append([d[:8],k,c,a,z,'topologyReference.shortTag',outer,ctx,j,time,words])
print(json.dumps(dict(counts=C,rows=sorted(R),unread=sum(map(len,W.values()))),indent=2,sort_keys=True))
