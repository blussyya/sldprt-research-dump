"""Read one bounded naming layout and independently indexed source features."""
from bisect import bisect_right
from collections import Counter,defaultdict
import json,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,203,226,268,312,567)]
from arrays import inputs,arrays,u16
from virtual import recover
from feature_nodes import candidates,features_tag,xml
from vertex_wrapper_spans import prefix,SENTINELS
from topology_naming_rows import naming,indexed_seconds
from face_poses import FACE,pose

C=Counter(); by=Counter();extra=Counter(); out=[]; pts=[]; misses=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
NAME=bytes.fromhex('fffeff06')+'Vertex'.encode('utf-16le')
SIGNED=bytes.fromhex('c7cfffffc7cfffff')
BASE={9000:16,10000:20,11000:20,14000:24}
S=defaultdict(list)
for r in json.load(open(sys.argv[3]))['rows']:S[r[0],r[1]].append(r)

def wide(c):
 return 43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<=16000 else 83

def high(t):return 0x8000<=t<0xfffe

def fields(b,p):
 out=naming(b,p)
 if out is None or not high(u16(b,p)):return
 link,ctx,id,stamp=out
 if 0<ctx<0x7fff and 0<id<1000000 and 700000000<=stamp<=2000000000:
  return u16(b,p),link,ctx,id,stamp

def rows(b,a,z,scope,cl):
 out=[]
 def walk(p,items,bank):
  if p==z:
   if len(items)>=2:out.append(items)
   return
  if len(items)>=7 or z-p<16:return
  head=fields(b,p)
  if head is None:return
  tag,link,ctx,subject,stamp=head
  if subject not in scope:return
  if items and head[1:3]!=items[0][2][1:3]:return
  possible=bank.get(tag,(16,20,24))
  for width in possible:
   end=p+width
   if end>z or end!=z and (z-end<16 or not high(u16(b,end))):continue
   word=struct.unpack_from('<I',b,p+16)[0] if width>=20 else None
   if word is not None and word>1024 or width==24 and b[p+20:p+24]!=bytes(4):continue
   new={**bank,tag:(width,)}
   walk(end,items+[[p,width,head,word]],new)
 walk(a,[],cl)
 return out

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 if c not in BASE:continue
 ks=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(ks) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures' or SENTINELS not in b:continue
  try:
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
   allNodes=sorted((a,k,names[k,n]) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in names)
   times=indexed_seconds(b,c,names)
  except BAD:continue
  ix=[r[0] for r in A]
  known=defaultdict(set);prior=set()
  for r in S[d[:8],i]:
   q,p,j,n,t,e,long=r[5:12]
   prior.add(p)
   for j0 in range(3):
    width=24 if j0==long else 20
    known[u16(b,j)].add(width)
    j+=width
  known={t:tuple(v) for t,v in known.items() if len(v)==1}
  seen=defaultdict(Counter)
  faces=[]
  for m in re.finditer(re.escape(FACE),b):
   try:
    o,n,_,R,_,v,z=pose(b,m.end())
    if abs(sum(x*x for x in n)-1)>1e-12:continue
    faces.append((m.start(),z,o,n,R,v))
   except BAD:continue
  for h in re.finditer(re.escape(SENTINELS),b):
   p=h.start()-20;q=p-wide(c)-7;j=p+38
   if q<0 or not prefix(b,p) or struct.unpack_from('<I',b,p+8)[0]!=3:continue
   if not (high(u16(b,q)) and high(u16(b,q+2)) and u16(b,q+4)==2
           and b[p-3]==0 and high(u16(b,p-2))):continue
   over=bisect_right(ix,q)-1
   if over<0:continue
   a,z,items,*_=A[over]
   picks=[(k,x) for k,x in enumerate(items) if x[1]+43<=q<x[4]]
   if len(picks)!=1:continue
   slot,pt=picks[0];off=pt[3]+2;e=pt[4]
   t=e-52-len(NAME)
   if t<j+32 or b[t+52:e]!=NAME or b[t:t+2]!=bytes(2) or b[t+18:t+26]!=SIGNED:continue
   save=struct.unpack_from('<I',b,t+30)[0]
   if not 3300<=save<=21000:continue
   C['exactPointAndParent']+=1
   C['knownStaticFrames']+=p in prior
   A0={k:(o,ty) for o,k,ty in allNodes if o<q}
   L=[]
   for width in range(12,45,4):
    for minus in (0,4):
     u=t-width-minus
     if u<j+32 or (minus and b[u:u+4]!=b'\xff'*4) or b[u+minus:t]!=bytes(width):continue
     for R0 in rows(b,j,u,A0,known):
      L.append([u,width,minus,R0])
   if len(L)!=1:
    C['noUniqueRows']+=1
    misses.append([d[:8],i,c,p,q,t,e,len(L),p in prior])
    continue
   u,width,minus,R0=L[0]
   C['oneRowLayout']+=1
   subjects=sorted({r[2][3] for r in R0})
   if len(subjects)>1:C['multiSource']+=1
   C['additionalWithoutStaticSeed']+=p not in prior
   for p0,w,h,word in R0[:-1]:
    tag0=h[0]
    if tag0 not in known:
     seen[tag0][w]+=1
     if len(seen[tag0])==1 and seen[tag0][w]>=2:
      known[tag0]=(w,)
      C['learnedWidthsFromEarlierRows']+=1
   for _,w,h,word in R0:
    C['sourceRows']+=1
    C['sourceChangeSecondMatches']+=h[-1] in times.get(h[-2],())
    extra[w]+=1
   by[c,len(R0),tuple(r[1] for r in R0),len(subjects)]+=1
   before=A[over-1][1] if over else 0;after=A[over+1][0] if over+1<len(A) else len(b)
   local=[r for r in faces if before<=r[0]<=after]
   vals=[[k,*A0[k]] for k in subjects]
   out.append([d[:8],i,c,a,z,q,p,j,u,t,e,width,minus,R0,vals,save,off,slot,len(local),p in prior])
   pts.append([d,i,c,s['name'],a,z,p,slot,off,struct.unpack_from('<2d',b,off),None,local])
print(json.dumps(dict(counts=C,forms=[[*k,n] for k,n in by.most_common(30)],
                       widths=extra,rows=sorted(out),misses=sorted(misses),pointRows=sorted(pts)),indent=2,sort_keys=True))
