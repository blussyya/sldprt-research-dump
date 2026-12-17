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
LITERAL=b'\xff\xff\x01\x00\x14\x00sgCircularPattCntDim'
SENTINEL=bytes([255])*8
TOL=1e-9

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
 assert b[x+8:x+12]==bytes([255])*4
 v=x+(22 if c>=10000 else 18 if c>=7000 else 14)
 n=u32(b,v)
 assert 1<n<=512
 meta=v+4+(21 if c<10000 else 23 if c<18000 else 24)
 assert struct.unpack_from('<IHH',b,meta)==(77,2,0)
 tail=meta+(14 if c<10000 else 12)
 assert b[tail:tail+4]==bytes(4)
 return n,v,tail+4

def counted_rows(b,a,c,n):
 q=a+2;choices=[]
 for stride in (126,127,131):
  past=q+stride*n
  links=[];records=[]
  try:
   for j in range(n):
    p=q+j*stride
    e,k,off,h=relation(b,p,c,2)
    assert k==57 and off in (26,28,29) and b[e-32:e-24]==SENTINEL
    assert e-p in (106,107)
    skip=4 if stride==131 else 0
    assert e+20+skip==p+stride
    if skip:assert b[e:e+4]==bytes([255])*4
    t=struct.unpack_from('<10H',b,e+skip)
    assert t[3]==j and max(t[1:3])<n
    links.append(t);records.append(h)
   assert all(links[l][2]==j and links[r][1]==j for j,(_,l,r,*_) in enumerate(links))
   pad=next((x for x in (0,2,4,6,8,10) if b[past:past+x]==bytes(x) and u16(b,past+x)>=0x8000),None)
   assert pad is not None
  except BAD:continue
  choices.append((past,links,records))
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
   try:n,v,finish=count_dim(b,a,c)
   except BAD:continue
   shapes=[]
   for width in range(106,150,2):
    k=a-width
    if k<8 or b[k-8:k]!=bytes(6)+bytes.fromhex('0100') or struct.unpack_from('<2H',b,k+18)!=(n,n):continue
    if b[a-14:a-10]!=bytes([255])*4 or b[a-10:a-6]!=bytes(4):continue
    hb=str(u16(b,a-18));slot=u16(b,a-16)
    if int(hb)<0x8000:continue
    shapes.append([k,slot])
   if len(shapes)!=1:continue
   k,slot=shapes[0]
   z=bisect_right(ends,k)-1
   if z<0:continue
   cn=context[z];nt=u16(b,finish)
   counts['boundedCircularHeaders']+=1
   if not 1<=nt<=2048:continue
   try:past,links,records=counted_rows(b,finish,c,nt)
   except BAD:continue
   origin=slot==65535
   if not origin and slot>=len(cn[2]):continue
   slotWay=slot
   if origin:slot=len(cn[2])
   xy=[struct.unpack_from('<2d',b,x[3]+2) for x in cn[2]]
   pivots=xy+[(0.0,0.0),(1e-6,0.0)] if origin else xy
   def paired(a,z,kind):
    if kind=='line':
     x,y=endpoints(b,cn[3],xy,a),endpoints(b,cn[3],xy,z)
     return list(zip(x,y)) if x and y else []
    if max(a,z)>=len(cn[4]) or min(a,z)<0:return []
    q,r=cn[4][a],cn[4][z]
    t,u=struct.unpack_from('<HH',b,q[3]);v,w=struct.unpack_from('<HH',b,r[3])
    x,y=u16(b,q[2]),u16(b,r[2])
    if max(t,u,v,w,x,y)>=len(xy):return []
    if t==u and v==w:
     if abs(math.dist(xy[t],xy[x])-math.dist(xy[v],xy[y]))>TOL:return []
     return [(xy[x],xy[y])]
    return [(xy[t],xy[v]),(xy[u],xy[w]),(xy[x],xy[y])]
   geometry=[];unsupported=[]
   if z+1<len(context) and context[z+1][0]<=past:continue
   complete=Counter()
   for j,(t,rr) in enumerate(zip(links,records)):
    osc=t[4]
    if not 1<=osc<=n:
     complete['outsideStep']+=1
     continue
    source,target=rr[0][1],rr[1][1]
    def check(pivot,num,sign,shift):
     if pivot>=len(pivots) or num<2:return None
     C=pivots[pivot];w=sign*math.tau*osc/num
     X,Y=math.cos(w),math.sin(w)
     errs={}
     for kind in ('line','arc'):
      g=paired(source,target+shift,kind)
      if not g or all(math.dist(p,C)<=TOL for p,_ in g):continue
      def moved(p):
       x,y=p[0]-C[0],p[1]-C[1]
       return C[0]+x*X-y*Y,C[1]+x*Y+y*X
      errs[kind]=max(math.dist(moved(p),q) for p,q in g)
     return errs
    recorded=check(slot,n,-1,0)
    if not recorded:
     if any((g:=paired(source,target,kind)) and all(math.dist(p,pivots[slot])<=TOL for p,_ in g)
            for kind in ('line','arc')):
      complete['zeroOrbitCannotCheckAngle']+=1
      unsupported.append([j,'zeroOrbit'])
     else:
      complete['noSupportedPair']+=1
      unsupported.append([j,'noSupportedPair'])
     continue
    complete['geometryRows']+=1
    if any(v<=TOL for v in recorded.values()):complete['clockwiseAtStoredCount']+=1
    C=[('reversedSign',slot,n,1,0),('oneMoreInstance',slot,n+1,-1,0),
       ('nextCentre',slot+1,n,-1,0),('nextTarget',slot,n,-1,1)]
    for label,centre,divisor,sign,shift in C:
     q=check(centre,divisor,sign,shift)
     if q:
      complete[label+'Tests']+=1
      exact=min(q.values())<=TOL
      complete[label+'Matches']+=exact
      if label=='reversedSign' and exact:
       complete['ambiguousHalfTurns']+=((2*osc)%n==0)
    geometry.append([j,osc,[key for key,v in recorded.items() if v<=TOL],min(recorded.values())])
   counts['originSlotLists' if origin else 'indexedCentreLists']+=1
   if origin:counts['verifiedOriginSlotRows']+=complete['clockwiseAtStoredCount']
   counts['allLinkedRows']+=nt
   counts.update(complete)
   if complete['geometryRows'] and complete['clockwiseAtStoredCount']==nt:
    counts['allRowsExact']+=1
   rows.append([d,i,c,k,a,finish,past,cn[0],n,nt,slotWay,complete,geometry,v,unsupported])
print(json.dumps(dict(counts=counts,rows=rows),indent=2))
