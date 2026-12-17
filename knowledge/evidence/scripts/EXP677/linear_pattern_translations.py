from bisect import bisect_right
from collections import Counter
import json,math,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,192,193,214)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from relations import endpoints,relation
from dimensions import object_tag
from manager import string

BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
LITERAL=b'\xff\xff\x01\x00\x12\x00sgLinearPattCntDim'
SENTINEL=bytes([255])*8
TOL=1e-9

def measure(b,context,k,dist,axis,links,records,count,shift,sign):
 _,_,pts,lines,arcs,_=context
 xy=[struct.unpack_from('<2d',b,r[3]+2) for r in pts]
 def line(a,z):
  if min(a,z)<0:return None
  q,r=endpoints(b,lines,xy,a),endpoints(b,lines,xy,z)
  if q is None or r is None:return None
  V=[tuple(w-u for u,w in zip(a,b)) for a,b in zip(q,r)]
  return V[0] if math.dist(*V)<=TOL else None
 def arc(a,z):
  if not (0<=a<len(arcs) and 0<=z<len(arcs)):return None
  r,s=arcs[a],arcs[z];ci,co=u16(b,r[2]),u16(b,s[2])
  if max(ci,co)>=len(pts):return None
  v=tuple(w-u for u,w in zip(xy[ci],xy[co]))
  a,b0=struct.unpack_from('<2H',b,r[3]);z,t=struct.unpack_from('<2H',b,s[3])
  if max(a,b0,z,t)>=len(pts):return None
  return v if all(math.dist(tuple(v+w for v,w in zip(xy[j],v)),xy[k])<=TOL
                  for j,k in ((a,z),(b0,t))) else None
 no=Counter()
 for (_,_,_,_,ordinal,*_),((_,a,_),(_,z,_)) in zip(links,records):
  guess=tuple(x*(ordinal*dist*sign) for x in axis)
  vv=[(kind,v) for kind,fn in [('line',line),('arc',arc)] if (v:=fn(a,z+shift)) is not None]
  matches=[kind for kind,v in vv if math.dist(v,guess)<=TOL]
  no['tested']+=bool(vv)
  no['match']+=bool(matches)
  for label in matches:no[label]+=1
  if len(matches)==1:no['sameTypeUnique']+=1
 return dict(no)

def count_dim(b,a,c):
 e=a+len(LITERAL)
 assert b[e:e+4]==bytes(4)
 q,tag,kind=object_tag(b,e+4)
 assert kind in (None,'moIntegerParameter_c')
 if u16(b,q)==0:x=q+2
 else:
  assert u16(b,q)>=0x8000 and b[q+2:q+5]==b'\xff\xfe\xff'
  x,name=string(b,q+2)
  assert 1<=len(name)<=16 and name.isprintable()
 assert b[x+8:x+12]==b'\xff'*4
 v=x+(22 if c>=10000 else 18 if c>=7000 else 14)
 n=u32(b,v)
 assert 1<n<=512
 meta=v+4+(21 if c<10000 else 23 if c<18000 else 24)
 assert struct.unpack_from('<IHH',b,meta)==(76,2,0)
 tail=meta+(14 if c<10000 else 12)
 assert b[tail:tail+4]==bytes(4)
 return n,v,tail+4

def counted_rows(b,a,c,n):
 q=a+2; past=q+126*n
 assert past+6<=len(b)
 links=[];records=[]
 for j in range(n):
  p=q+j*126
  e,k,off,h=relation(b,p,c,2)
  assert (e-p,k,off)==(106,57,28) and b[e-32:e-24]==SENTINEL
  t=struct.unpack_from('<10H',b,e)
  assert t[3]==j and max(t[1:3])<n
  links.append(t);records.append(h)
 assert all(links[l][2]==j and links[r][1]==j for j,(_,l,r,*_) in enumerate(links))
 assert b[past:past+4]==bytes(4) and u16(b,past+4)>=0x8000
 return past,links,records

counts=Counter()
rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures' or LITERAL not in b:continue
  base=list(arrays(b,c));more,_=recover(b,c,base)
  context=sorted(base+[r[0] for r in more],key=lambda x:x[0])
  ends=[x[1] for x in context]
  for m in re.finditer(re.escape(LITERAL),b):
   a=m.start()
   try:n,v,distAt=count_dim(b,a,c)
   except BAD:continue
   candidates=[]
   for width in (84,88,92,96):
    k=a-width
    if k<4 or b[k-4:k]!=b'\0\0\1\0':continue
    if u32(b,k+8)!=1 or u16(b,k+12)!=0:continue
    x,y,q,w=struct.unpack_from('<4H',b,k+14)
    if not (x==q and y==w and sorted((x,y))==[1,n]):continue
    axis=struct.unpack_from('<2d',b,k+26)
    if not all(math.isfinite(x) for x in axis) or abs(math.hypot(*axis)-1)>1e-12:continue
    candidates.append([k,axis])
   if len(candidates)!=1:continue
   k,axis=candidates[0]
   counts['onePatternCountMatches']+=1
   z=bisect_right(ends,k)-1
   if z<0:continue
   cn=context[z]
   dist=struct.unpack_from('<d',b,distAt)[0]
   if not (math.isfinite(dist) and 1e-9<abs(dist)<10):continue
   at=distAt+10
   nt=u16(b,at)
   if not 1<=nt<=2048:continue
   try:past,links,records=counted_rows(b,at,c,nt)
   except BAD:continue
   if z+1<len(context) and past>=context[z+1][0]:continue
   if not all(1<=l[4]<n for l in links):
    counts['ordinalOutsideTypedCount']+=1
    continue
   counts['completePatternRows']+=nt
   counts['completePatternLists']+=1
   good=measure(b,cn,k,dist,axis,links,records,n,0,1)
   shifted=measure(b,cn,k,dist,axis,links,records,n,1,1)
   reversed=measure(b,cn,k,dist,axis,links,records,n,0,-1)
   shiftedStep=measure(b,cn,k,struct.unpack_from('<d',b,distAt+2)[0],axis,links,records,n,0,1)
   counts['exactSignedTranslations']+=good.get('match',0)
   counts['shiftedSlotMatches']+=shifted.get('match',0)
   counts['reversedSignMatches']+=reversed.get('match',0)
   counts['shiftedStepMatches']+=shiftedStep.get('match',0)
   counts['geometricAllRowsAgree']+=good.get('match',0)==nt
   rows.append([d,i,c,cn[0],k,a,v,distAt,at,past,n,nt,good,shifted,reversed,shiftedStep])
print(json.dumps(dict(counts=counts,rows=sorted(rows)),indent=2))
