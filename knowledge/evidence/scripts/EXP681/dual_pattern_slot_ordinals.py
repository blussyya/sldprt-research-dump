from bisect import bisect_right
from collections import Counter
import json,math,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,192,193,213,214)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from relations import endpoints,relation
from dimensions import object_tag
from manager import string
from chains import CHAIN,records as chain_rows,entities,closed

BAD=(AssertionError,IndexError,KeyError,TypeError,ValueError,UnicodeError,struct.error)
LITERAL=b'\xff\xff\x01\x00\x12\x00sgLinearPattCntDim'
SENTINEL=bytes([255])*8
TOL=1e-9

def chain_shapes(b,ctx,left,right):
 _,_,pts,lines,arcs,_=ctx
 initial=b.find(CHAIN)
 if initial<0 or b.count(CHAIN)!=1:return {}
 byP,_=entities(b,ctx)
 rp={}
 for t,z,ordinal,kind,candidates in chain_rows(b,initial):
  if t<left or z>right:continue
  selected=[(a,ids) for a,p,tag,ids in candidates if closed(ids,byP) is True]
  if len(selected)==1:
   a,ids=selected[0]
   rp[a]=(z,ordinal,ids,kind,t)
 groups=[]
 for a,row in sorted(rp.items()):
  if groups and groups[-1][-1][1]==a:groups[-1].append([a,*row])
  else:groups.append([[a,*row]])
 shapes={}
 xyz=[struct.unpack_from('<2d',b,r[3]+2) for r in pts]
 for kind,curves in [('line',lines),('arc',arcs)]:
  for r in curves:
   p,id0,t=r[1],u32(b,r[1]),r[3]
   x,y=struct.unpack_from('<2H',b,t)
   if max(x,y)>=len(xyz):continue
   ix=[x,y]
   if kind=='arc':
    n=u16(b,r[2])
    if n>=len(xyz):continue
    ix.append(n)
   shapes.setdefault(id0,[]).append([kind,[xyz[j] for j in ix]])
 full=[]
 for group in groups:
  n=len(group)
  if n<2 or struct.unpack_from('<2I',b,group[0][0]-8)!=(n,n):continue
  if sorted(x[2] for x in group)!=list(range(n)):continue
  if any(x[4]!=6 or len(x[3])!=4 for x in group):continue
  selected={}
  for a,z,j,ids,kind,t in group:
   v=[shapes.get(k,[]) for k in ids]
   if any(len(r)!=1 for r in v) or sorted(q[0][0] for q in v)!=['arc','arc','line','line']:break
   selected[j]=(t+2,[q[0] for q in v])
  if len(selected)==n:full.append(selected)
 return full[0] if len(full)==1 else {}

def measure(b,context,step1,axis1,step2,axis2,links,records,slotShapes,slotMode,shift,scheme):
 _,_,pts,lines,arcs,_=context
 xy=[struct.unpack_from('<2d',b,r[3]+2) for r in pts]
 def line(a,z):
  if min(a,z)<0:return []
  q,r=endpoints(b,lines,xy,a),endpoints(b,lines,xy,z)
  if q is None or r is None:return []
  V=[tuple(w-u for u,w in zip(x,y)) for x,y in zip(q,r)]
  return [V[0]] if math.dist(*V)<=TOL else []
 def arc(a,z):
  if not (0<=a<len(arcs) and 0<=z<len(arcs)):return []
  r,s=arcs[a],arcs[z];ci,co=u16(b,r[2]),u16(b,s[2])
  if max(ci,co)>=len(pts):return []
  v=tuple(w-u for u,w in zip(xy[ci],xy[co]))
  a,b0=struct.unpack_from('<2H',b,r[3]);z,t=struct.unpack_from('<2H',b,s[3])
  if max(a,b0,z,t)>=len(pts):return []
  return [v] if all(math.dist(tuple(h+x for h,x in zip(xy[j],v)),xy[k])<=TOL
                  for j,k in ((a,z),(b0,t))) else []
 def moved(q,r,guess):
  if q[0]!=r[0]:return False
  def exact(a,b):return all(math.dist(tuple(h+x for h,x in zip(v,guess)),z)<=TOL for v,z in zip(a,b))
  points=r[1];other=[points[1],points[0],*points[2:]]
  return exact(q[1],points) or exact(q[1],other)
 no=Counter(); verdicts=[]
 for j,(words,((_,a,_),(_,z,_))) in enumerate(zip(links,records)):
  z+=shift
  u,v=(words[x] for x in scheme)
  guess=tuple(x*(u*step1)+y*(v*step2) for x,y in zip(axis1,axis2))
  if slotMode:
   if a not in slotShapes or z not in slotShapes:continue
   s,t=slotShapes[a],slotShapes[z]
   test=[sum(moved(q,r,guess) for r in t[1]) for q in s[1]]
   match=all(x==1 for x in test)
   no['tested']+=1
   no['match']+=match
   no['primitivePairs']+=sum(x==1 for x in test)
   verdicts.append([j,a,z,u,v,s[0],t[0],sum(x==1 for x in test)])
   continue
  vals=[(kind,v) for kind,fn in [('line',line),('arc',arc)] for v in fn(a,z)]
  matches={kind for kind,v in vals if math.dist(v,guess)<=TOL}
  no['tested']+=bool(vals)
  no['match']+=bool(matches)
  for kind in matches:no[kind]+=1
  if bool(matches):verdicts.append([j,a,z,u,v,sorted(matches)])
 return dict(no),verdicts

def count_dim(b,a,c,literal):
 e=a+(len(LITERAL) if literal else 2)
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
 assert b[tail:tail+4]==(bytes(4) if literal else bytes.fromhex('01000000'))
 return n,v,tail+4

def counted_rows(b,a,c,n):
 q=a+2;choices=[]
 for skip in (0,4):
  p=q;links=[];records=[]
  try:
   for j in range(n):
    e,k,off,h=relation(b,p,c,2)
    assert k==57 and off in (26,28,29) and b[e-32:e-24]==SENTINEL
    assert e-p==(107 if off==29 else 106)+sum(len(x[2])+4 for x in h if x[2] is not None)
    if skip:assert b[e:e+4]==bytes([255])*4
    t=struct.unpack_from('<10H',b,e+skip)
    assert t[3]==j and max(t[1:3])<n
    links.append(t);records.append(h);p=e+20+skip
   assert all(links[l][2]==j and links[r][1]==j for j,(_,l,r,*_) in enumerate(links))
   pad=next((x for x in (0,2,4,6,8,10) if b[p:p+x]==bytes(x) and u16(b,p+x)>=0x8000),None)
   assert pad is not None
  except BAD:continue
  choices.append((p,links,records))
 if len(choices)!=1:raise ValueError('pattern stride or end not determined')
 return choices[0]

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
   try:n,v,distAt=count_dim(b,a,c,True)
   except BAD:continue
   candidates=[]
   for width in (84,88,92,96):
    k=a-width
    if k<4 or b[k-4:k]!=bytes.fromhex('00000200'):continue
    if u32(b,k+8)!=1 or u16(b,k+12)!=0:continue
    x,y,q,w=struct.unpack_from('<4H',b,k+14)
    if not (x==q and y==w and min(x,y)>1 and n in (x,y)):continue
    axis=struct.unpack_from('<2d',b,k+26)
    if not all(math.isfinite(x) for x in axis) or abs(math.hypot(*axis)-1)>1e-12:continue
    candidates.append([k,axis,x,y])
   if len(candidates)!=1:continue
   k,axis,x,y=candidates[0];counts['firstPatternHeader']+=1
   s2=distAt+(8 if c<10000 else 10)
   if b[s2+12:s2+22]!=b[k+12:k+22]:
    continue
   dist=struct.unpack_from('<d',b,distAt)[0]
   axis2=struct.unpack_from('<2d',b,s2+26)
   if abs(math.hypot(*axis2)-1)>1e-12:
    continue
   D2=[]
   for w in range(70,125,2):
    q=s2+w
    if u16(b,q)<=0x8000:continue
    try:n2,v2,sp2=count_dim(b,q,c,False)
    except BAD as err:
     continue
    if sorted([n,n2])!=sorted([x,y]):
     continue
    dist2=struct.unpack_from('<d',b,sp2)[0]
    if not all(math.isfinite(f) and 1e-9<abs(f)<10 for f in (dist,dist2)):continue
    at=sp2+10
    nt=u16(b,at)
    if not 1<=nt<=2048:continue
    try:past,links,records=counted_rows(b,at,c,nt)
    except BAD as exc:
     continue
    D2.append([q,n2,v2,sp2,at,nt,past,dist2,links,records])
   if len(D2)!=1:continue
   q,n2,v2,sp2,at,nt,past,dist2,links,records=D2[0]
   z=bisect_right(ends,k)-1
   if z<0 or z+1<len(context) and past>=context[z+1][0]:continue
   cn=context[z]
   counts['twoDirectionsCounted']+=1
   names={h[2] for rr in records for h in rr if h[2] is not None}
   slotMode='sgSlotHandle' in names
   if slotMode and names!={'sgSlotHandle'}:continue
   if slotMode and len({h[0] for rr in records for h in rr if h[0]!=65535})!=1:continue
   right=context[z+1][0] if z+1<len(context) else len(b)
   slots=chain_shapes(b,cn,past,right) if slotMode else {}
   primary=(6,8)
   if not all(0<=t[6]<n and 0<=t[8]<n2 and (t[6] or t[8]) for t in links):continue
   base,verified=measure(b,cn,dist,axis,dist2,axis2,links,records,slots,slotMode,0,primary)
   shifted,_=measure(b,cn,dist,axis,dist2,axis2,links,records,slots,slotMode,1,primary)
   wrong,_=measure(b,cn,dist,axis,dist2,axis2,links,records,slots,slotMode,0,(4,8))
   swapped,_=measure(b,cn,dist,axis,dist2,axis2,links,records,slots,slotMode,0,(8,6))
   counts['linkedRows']+=nt
   counts['tested']+=base.get('tested',0)
   counts['matched']+=base.get('match',0)
   counts['heldSlotPattern']+=slotMode
   counts['shiftedTarget']+=shifted.get('match',0)
   counts['shiftedTargetTests']+=shifted.get('tested',0)
   counts['wrongFirstWord']+=wrong.get('match',0)
   counts['swappedOrdinals']+=swapped.get('match',0)
   rows.append([d,i,c,cn[0],k,a,v,distAt,s2,q,v2,sp2,at,past,n,n2,nt,slotMode,
                base,shifted,wrong,swapped,verified])
print(json.dumps(dict(counts=counts,rows=sorted(rows)),indent=2))
