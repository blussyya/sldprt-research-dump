"""Check which row carries the long name trailer."""
from collections import Counter,defaultdict
from pathlib import Path
import json,struct,sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,312)]
from arrays import inputs
from vertex_wrapper_spans import prefix

C=Counter();W=defaultdict(list);R=[]
for r in json.load(open(sys.argv[3]))['proofs']:W[r[0],r[1]].append(r)
ROW=struct.Struct('<HHHHiII')
def layout(b,at,long_at,observed):
 rows=[]
 for j in range(3):
  a,ctx,link,ref,ident,stamp,word=ROW.unpack_from(b,at)
  if not (0x8000<=a<0xfffe and ctx==0 and 0x8000<=link<0xfffe
          and 0<ref<0x7fff and ident>0 and 700000000<=stamp<=2000000000):
   return
  rows.append([a,link,ref,ident,stamp,word,j==long_at])
  at+=20
  if j==long_at:
   if b[at:at+4]!=bytes(4):return
   at+=4
 if any(r[1:5]!=rows[0][1:5] for r in rows):return
 short=[r[0] for r in rows if not r[6]]
 if short[0]!=short[1] or short[0]==rows[long_at][0]:return
 if [r[5] for r in rows]!=observed:return
 return rows
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if not any(k[0]==d for k in W):continue
 for s in f['streams']:
  b,i=s['data'],s['id']
  if (d,i) not in W:continue
  for d,i,c,a,z,tag,at,j,n,order,feat,sec,t,bound,word,off,slot in W[d,i]:
   assert prefix(b,at)
   assert j==at+38
   L=[(k,r) for k in range(3) if (r:=layout(b,j,k,list(map(int,order.split(',')))))]
   C['checked']+=1
   C['oneLongPosition']+=len(L)==1
   if len(L)!=1:continue
   p,r=L[0]
   assert r[0][3:5]==[feat,sec]
   C['order.'+order]+=1
   C['longPosition.'+str(p)]+=1
   C['distinctShortWords']+=r[(p+1)%3][-2]!=r[(p+2)%3][-2]
   C['crossRoleWordCollision']+=any(q[-2]==r[p][-2] for q in r if not q[-1])
   R.append([d,i,c,at,p,[[bool(q[-1]),q[-2]] for q in r],r[0][2],feat,sec,tag,n,bound,off,slot])
print(json.dumps(dict(counts=C,rows=sorted(R)),indent=2,sort_keys=True))
