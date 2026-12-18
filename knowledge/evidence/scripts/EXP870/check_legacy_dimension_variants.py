"""Check the eight-byte handle pair in save-code 4700 dimensions."""
from bisect import bisect_right
from collections import Counter,defaultdict
import lzma
import json,math,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,195,214,602)]
from parameters import candidates,features_tag,inputs,keyword,short
from arrays import arrays,u16
from virtual import recover
from dimensions import object_tag,measure
from circle_dimension_geometry import radius

C=Counter()
rows=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
T=1e-9
def h(b,p):
 tag,slot,neg=struct.unpack_from('<HHi',b,p)
 if 0x8000<=tag<0xfffe and neg==-1 and slot<1024:
  return tag,slot
def short_tag(b,p):
 return 0x8000 <= u16(b,p) < 0xfffe
def estimates(b,sketch,typ,hs):
 _,_,points,lines,arcs,_=sketch
 xy=[struct.unpack_from('<2d',b,r[3]+2) for r in points]
 u,v=[h[1] for h in hs]
 def slot(n):
  return xy[n] if 0<=n<len(xy) else None
 def line(n):
  if not 0<=n<len(lines):return
  a,c=struct.unpack_from('<2H',b,lines[n][3]);p,q=slot(a),slot(c)
  if p is None or q is None:return
  dx,dy=q[0]-p[0],q[1]-p[1];d=math.hypot(dx,dy)
  if d>T:return p,dx/d,dy/d
 def dist(p,l):
  if p is None or l is None:return
  q,x,y=l
  return abs(x*(p[1]-q[1])-y*(p[0]-q[0]))
 def arc(n):
  if not 0<=n<len(arcs):return
  q=arcs[n]
  a,c=struct.unpack_from('<2H',b,q[3]);o=u16(b,q[2]);return slot(o),slot(a),slot(c)
 L,R=line(u),line(v)
 result={}
 if typ==2:
  if L and R:
   d=max(-1,min(1,L[1]*R[1]+L[2]*R[2]));ang=math.acos(d)
   result['lineAngle']=ang
   result['lineAngleSupplement']=math.pi-ang
  return result
 if L and R and abs(L[1]*R[2]-L[2]*R[1])<1e-12:
  sep=dist(L[0],R)
  result['parallelLineDistance']=sep
  if typ==41:result['twiceParallelLineDistance']=2*sep
 if typ!=1:return result
 a,c=slot(u),slot(v)
 if a is not None and c is not None:
  result.update(pointDistance=math.dist(a,c),coordinateUDistance=abs(a[0]-c[0]),coordinateVDistance=abs(a[1]-c[1]))
 for j,x in enumerate((dist(a,R),dist(c,L))):
  if x is not None:result['pointToLine'+str(j)]=x
 for j,(A,B) in enumerate(((arc(u),R),(arc(v),L))):
  if A is not None and B is not None:
   for label,p in zip(('Centre','Start','End'),A):
    value=dist(p,B)
    if value is not None:result['arc'+label+'ToLine'+str(j)]=value
 return result


def convert(text):
 text=text.replace('<MOD-DIAM>','').replace(',','.')
 if text.endswith('°'):return {'degrees':math.radians(float(text[:-1]))}
 i=float(text);return {'millimetres':i/1000,'inches':i*0.0254}

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if c!=4700:continue
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 key={};labs={}
 try:key,labs=keyword(kw)
 except BAD:pass
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures':continue
  try:
   N=list(short(b,features_tag(b),c))
   ns=sorted((a,k,key[k,n],n) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in key)
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
  except BAD:continue
  ix=[r[0] for r in A]
  for (p,_,a,label),(z,*_) in zip(N,N[1:]):
   if not 77<=z-a<=512 or b[a+8:a+11]!=bytes(3):continue
   typ,n,flag=struct.unpack_from('<IHH',b,a+29)
   if not 0<=typ<=100 or n!=2 or flag not in (0,1):continue
   hs=[h(b,a+43),h(b,a+51)]
   if not all(hs):continue
   if b[a+59:a+69]!=b'\x01\0'*3+bytes(4) or not short_tag(b,a+69) or b[a+71:a+75]!=bytes(4) or not short_tag(b,a+75):continue
   C['guarded']+=1
   C['shiftedSlotShape']+=sum(h(b,a+43+d0) is not None and h(b,a+51+d0) is not None for d0 in (-2,2))
   x=struct.unpack_from('<d',b,a)[0]
   j=bisect_right(ix,p)-1
   if j<0:continue
   sketch=A[j];s0,s1,_,_,_,_=sketch
   if s1>=p:continue
   scope=next((r for r in reversed(ns) if r[0]<p),None)
   prior=next((r for r in reversed(ns) if r[0]<s0),None)
   if scope is None or scope!=prior or scope[2]!='Sketch':continue
   C['sameCheckedSketch']+=1
   declared=sorted(labs.get(label+'@'+scope[3],[]))
   predicted=estimates(b,sketch,typ,hs)
   rows.append(dict(file=d,stream=i,feature=scope[1],name=label,start=p,valueAt=a,nextAt=z,
                    kind=typ,flag=flag,handles=hs,saved=x,declared=declared,estimates=predicted))

P={(q['file'],q['stream'],q['feature'],q['nextAt']):q for q in rows}
checked=[]
stats=Counter()
for q in rows:
 if q['kind']==2 and 'lineAngle' in q['estimates']:
  a=q['estimates']['lineAngle']
  stats[f"type2Flag{q['flag']}Compared"]+=1
  stats[f"type2Flag{q['flag']}Matches"]+=abs(a-q['saved'])<=T
 if q['flag']!=0:continue
 k=(q['file'],q['stream'],q['feature'],q['start'])
 prev=P.get(k); assert prev is not None
 assert (prev['flag'],prev['name'],prev['kind'],prev['handles'])==(1,q['name'],q['kind'],q['handles'])
 assert len(q['declared'])==1
 text,=q['declared'];conversions=convert(text)
 units=[u for u,v in conversions.items() if abs(v-q['saved'])<=T]
 e={k:abs(v-q['saved']) for k,v in q['estimates'].items()}
 fits=[k for k,v in e.items() if v<=T]
 assert len(units)==1 and fits,(q['file'],q['valueAt'],units,e)
 if q['kind']==2:
  assert 'lineAngle' in fits and e['lineAngleSupplement']>T
 if q['kind']==41:
  assert fits==['twiceParallelLineDistance'] and e['parallelLineDistance']>T
 if 'arcCentreToLine0' in fits and e.get('arcStartToLine0',0)>T:
  stats['centreNotRim']+=1
 stats['flag0Checked']+=1
 stats['distinctImmediateFlag1']+=abs(prev['saved']-q['saved'])>T
 checked.append({k:q[k] for k in ('file','stream','feature','name','valueAt','kind','saved','declared')}|
                dict(unit=units[0],earlier=[prev['valueAt'],prev['saved']],fits=fits,maxResidual=max(e[k] for k in fits)))
print(json.dumps(dict(guarded=C,byKind={str(k):sum(1 for q in rows if q['kind']==k) for k in sorted({q['kind'] for q in rows})},
                      stats=stats,rows=sorted(checked,key=lambda q:(q['file'],q['stream'],q['valueAt']))),sort_keys=True))
