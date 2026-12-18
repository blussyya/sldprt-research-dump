from pathlib import Path
from collections import Counter
import json,struct,sys,math
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,193,195)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from parameters import candidates,features_tag,short
A=62968;T=1e-9

def read(b,p,n):
 assert b[p+8:p+12]==b'\xff'*4
 Q=[k for k in (26,28,29) if 1<=u32(b,p+k)<=85 and u16(b,p+k+4) in (2,3)]
 off,=Q;k=u32(b,p+off);uses=u16(b,p+off+4);f=u16(b,p+off+6)
 assert f in (0,1)
 q=p+off+(16 if off==26 else 14)
 hs=[]
 for _ in range(n):
  t,i,bits=struct.unpack_from('<HHI',b,q);assert 0x8000<=t<0xfffe and bits==0xffffffff
  hs.append([t,i]);q+=8
 q+=(0,40,6)[n-1]
 return q,k,uses,f,hs,off


import re

def anchors(b,tag):
 lead=struct.pack('<H',tag)+b'\xff\xfe\xff'
 for m in re.finditer(re.escape(lead)+rb'(.)',b,re.S):
  a=m.start();n=m[1][0]
  if not 1<=n<=128:continue
  p=a+6+2*n
  if p+80>len(b):continue
  try: name=b[a+6:p].decode('utf-16le')
  except UnicodeError:continue
  if not all(c.isprintable() for c in name):continue
  if b[p:p+8]!=bytes(7)+b'\x40' or b[p+8:p+14]!=b'\xff'*4+bytes(2):continue
  if re.fullmatch(r'D[0-9]+',name):continue
  q=p+14
  if struct.unpack_from('<IHH',b,q+29)!=(2,2,0) or b[q+8:q+11]!=bytes(3):continue
  if b[q+59:q+73]!=bytes.fromhex('0100010001000000000000000000'):continue
  yield a,q,name

def check(f,s,start,value,name,end,groups):
 b=s['data'];tag=features_tag(b)
 first=list(arrays(b,4700));extra,_=recover(b,4700,first)
 sketch=max((q for q in first+[x[0] for x in extra] if q[1]<start),key=lambda x:x[0])
 a,z,points,segments,arcs,_=sketch
 features=list(candidates(b,tag))
 owner=next((q for q in reversed(features) if q[0]<a),None)
 assert owner is not None and owner==next(q for q in reversed(features) if q[0]<start)
 XY=[struct.unpack_from('<2d',b,x[3]+2) for x in points]
 lines=[struct.unpack_from('<2H',b,x[3]) for x in segments]
 eh=[struct.unpack_from('<HHI',b,value+43+8*j) for j in (0,1)]
 assert all(0x8000<=h[0]<0xfffe and h[2]==0xffffffff for h in eh)
 assert eh[0][0]==eh[1][0]
 lt=eh[0][0]
 pt={t for g in groups for r in g[2] for t,i in r[5] if t!=lt}
 assert len(pt)==1
 pt,=pt
 assert all(i<len(lines if t==lt else XY) for g in groups for r in g[2] for t,i in r[5])
 prior=[]
 for pos,_,at,n in short(b,tag,4700):
  if z<=pos<start and 0<value-at<512 and b[at+43:at+59]==b[value+43:value+59]:
   if struct.unpack_from('<IHH',b,at+29)==(2,2,1):prior.append([at,n,struct.unpack_from('<d',b,at)[0]])
 assert prior
 def edge(i):return [XY[j] for j in lines[i]]
 def vector(a,c):return [y-x for x,y in zip(a,c)]
 def dot(a,c):return sum(x*y for x,y in zip(a,c))
 def axis(i):
  u=vector(*edge(i));mag=math.hypot(*u);assert mag>T
  return [x/mag for x in u]
 def signed(p,i):
  q=edge(i)[0];x,y=axis(i);u,v=vector(q,p)
  return x*v-y*u
 def symmetry(p,q,j):
  x,y=axis(j);d=signed(XY[q],j)
  return math.dist(XY[p],(XY[q][0]+2*y*d,XY[q][1]-2*x*d))
 actual=math.acos(max(-1,min(1,dot(axis(eh[0][1]),axis(eh[1][1])))))
 saved=struct.unpack_from('<d',b,value)[0]
 assert abs(saved-actual)<T and abs(prior[-1][2]-actual)>T
 D=f['sha'];i=s['id'];fields=[]
 def mark(a,z,k):
  if a<z:fields.append([D[:8],i,a,z,'legacySketchTail.'+k])
 mark(value,value+8,'angleRadians')
 mark(value+8,value+29,'angleWordsUnknown')
 mark(value+29,value+33,'angleKind')
 mark(value+33,value+35,'anglePairWordUnknown')
 mark(value+35,value+37,'angleSelector')
 mark(value+37,value+43,'angleBeforeHandlesUnknown')
 for h in (value+43,value+51):
  mark(h,h+2,'lineHandleTag');mark(h+2,h+4,'lineSlot');mark(h+4,h+8,'handleSentinel')
 mark(value+59,value+73,'angleFooterUnknown')
 totals=Counter();out=[]
 for off,g_end,items in groups:
  mark(off,off+2,'relationCount')
  rows=[]
  for p,q,kind,number,flag,H,o in items:
   n=len(H);ids=[x[1] for x in H];roles=[x[0] for x in H]
   r=abs(o)
   mark(p,p+r,'relationPrefixUnknown');mark(p+r,p+r+4,'relationKind')
   mark(p+r+4,p+r+6,'relationDispatchWordUnknown');mark(p+r+6,p+r+8,'relationSelector')
   h=p+r+(16 if r==26 else 14)
   mark(p+r+8,h,'relationBeforeHandlesUnknown')
   for t,l in H:
    mark(h,h+2,'pointHandleTag' if t==pt else 'lineHandleTag')
    mark(h+2,h+4,'pointSlot' if t==pt else 'lineSlot');mark(h+4,h+8,'handleSentinel')
    h+=8
   mark(h,q,'relationFooterUnknown')
   scores={}
   if n==1 and kind in (4,5) and roles==[lt]:
    V=vector(*edge(ids[0]));j=5-kind
    scores=dict(axis=abs(V[j]),wrongAxis=abs(V[1-j]))
    totals[f'axisCheckedFlag{flag}']+=1;totals[f'axisMatchFlag{flag}']+=scores['axis']<T
   elif n==2 and kind==7 and roles==[lt,lt]:
    scores=dict(perpendicular=abs(dot(axis(ids[0]),axis(ids[1]))))
    totals['rightAngleChecked']+=1;totals['rightAngleMatch']+=scores['perpendicular']<T
   elif n==2 and kind==27 and roles==[lt,lt]:
    scores=dict(onLine=max(abs(signed(p,ids[1])) for p in edge(ids[0])))
    totals['coincidentLinesChecked']+=1;totals['coincidentLinesMatch']+=scores['onLine']<T
   elif n==2 and kind==9 and sorted(roles)==sorted((pt,lt)):
    scores=dict(onLine=abs(signed(XY[ids[roles.index(pt)]],ids[roles.index(lt)])))
    totals['pointOnLineChecked']+=1;totals['pointOnLineMatch']+=scores['onLine']<T
   elif n==3 and kind==11 and roles==[pt,pt,lt]:
    y,w,j=ids; scores=dict(symmetry=symmetry(y,w,j))
    if j:scores['wrongSymmetryLine']=symmetry(y,w,j-1)
    totals[f'symmetryCheckedFlag{flag}']+=1;totals[f'symmetryMatchFlag{flag}']+=scores['symmetry']<T
   rows.append([p,q,kind,number,flag,H,scores])
  out.append([off,g_end,rows])
 mark(end,end+10,'trailerUnknown');mark(end+10,end+12,'nextObjectTag');mark(end+12,end+14,'nextObjectWordUnknown')
 assert fields[0][2]==value and fields[-1][3]==end+14
 assert all(s[3]==t[2] for s,t in zip(fields,fields[1:]))
 return dict(file=D,stream=i,sketch=owner[2],sketchStart=a,dimensionName=name,angleAt=value,savedAngle=saved,
             angleResidual=abs(actual-saved),lineSlots=[h[1] for h in eh],previous=prior[-1],groups=out,
             trailer=end,counts=totals,fields=fields)

out=[];counts=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 if f['version']!=4700:continue
 counts['parts']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  counts['streams']+=1
  b=s['data']
  try:G=list(anchors(b,features_tag(b)))
  except (AssertionError,IndexError,ValueError,struct.error):continue
  for a,q,name in G:
   counts['typedNamedAngles']+=1
   try:
    p=q+73;groups=[]
    for n in (1,2,3):
     lo=p;c=u16(b,p);assert 0<c<100;p+=2;rows=[]
     for _ in range(c):
      e,k,num,flag,H,kindAt=read(b,p,n)
      assert num==2 or (num==3 and n==2 and k==7)
      rows.append([p,e,k,num,flag,H,kindAt]);p=e
     groups.append([lo,p,rows])
    assert b[p:p+10]==bytes(10) and u16(b,p+10)>=0x8000
   except (AssertionError,IndexError,ValueError,struct.error):continue
   counts['closedTrailers']+=1
   counts['shiftedStartChecks']+=2
   for d in (-2,2):
    try:
     C=q+73+d
     for n in (1,2,3):
      k=u16(b,C);C+=2;assert 0<k<100
      for _ in range(k):C,*_=read(b,C,n)
     assert C==p
    except (AssertionError,IndexError,ValueError,struct.error):continue
    raise AssertionError('shifted count reached the same trailer')
   out.append(check(f,s,a,q,name,p,groups))
print(json.dumps(dict(screen=counts,results=sorted(out,key=lambda r:(r['file'],r['stream'],r['angleAt']))),sort_keys=True))
