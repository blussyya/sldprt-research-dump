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

C=Counter(); forms=Counter(); out=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
T=1e-9
W=defaultdict(set)
if len(sys.argv)>3:
 gate=Path(sys.argv[3])
 data=lzma.open(gate,'rt') if gate.suffix=='.xz' else gate.open()
 with data as source:
  limits=json.load(source)['rows']
 for r in limits:
  if r[4]-r[3]==77:W[r[0],r[1]].add((r[3],r[4]))
def h(b,p):
 tag,slot,neg=struct.unpack_from('<HHi',b,p)
 if 0x8000<=tag<0xfffe and neg==-1 and slot<1024:
  return tag,slot
def short_tag(b,p):
 return 0x8000 <= u16(b,p) < 0xfffe
classes=('sgPntPntDist','sgPntPntHorDist','sgPntPntVertDist','sgPntLineDist','sgLLDist','sgCircleDim')
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if c!=4700 or W and not any(k[0]==d for k in W):continue
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 key={}
 try:key,_=keyword(kw)
 except BAD:pass
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures' or W and not W.get((d,i)):continue
  try:
   N=list(short(b,features_tag(b),c))
   ns=sorted((a,k,key[k,n]) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in key)
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
  except BAD:continue
  ix=[r[0] for r in A]
  for (p,_,a,label),(z,*_) in zip(N,N[1:]):
   if W and (a,z) not in W[d,i]:continue
   if z-a!=77 or b[a+8:a+11]!=bytes(3):continue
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
   K={}
   for kind in classes:
    y=measure(b,sketch,kind,hs)
    if y is None:continue
    if kind=='sgCircleDim' and typ==15:y*=2
    K[kind]=abs(y-abs(x))<=T
    forms[typ,flag,kind,False]+=1
    forms[typ,flag,kind,True]+=K[kind]
   typClassOffset=None; cls=None
   for q in range(max(0,p-35),p-5):
    if not b.startswith(b'\xff\xff\x01\x00',q):continue
    try:e,_,cl=object_tag(b,q)
    except BAD:continue
    if cl in classes and e+6==p and b[e:e+4]==bytes(4):
     cls=cl;typClassOffset=q
   H=[ty for ty,v in K.items() if v]
   V=[hs[0][1],hs[1][1]]
   out.append([d,i,c,p,a,z,s0,scope[1],typ,flag,hs,H,typClassOffset,cls])
print(json.dumps(dict(counts=C,forms=[[*k,n] for k,n in sorted(forms.items())],rows=sorted(out)),indent=2,sort_keys=True))
