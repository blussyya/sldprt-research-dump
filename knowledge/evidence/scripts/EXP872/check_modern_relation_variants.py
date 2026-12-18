from pathlib import Path
from collections import Counter
import json,struct,sys,math
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,193)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from relations import relation,checks
END=b'\xff'*4

def read(b,p,arity):
 assert b[p+8:p+12]==END
 off,=tuple(x for x in (26,28,29) if 1<=u32(b,p+x)<=85 and u16(b,p+x+4) in (2,3))
 k=u32(b,p+off);u=u16(b,p+off+4);f=u16(b,p+off+6)
 assert u==2 or (u==3 and arity==2 and k in (7,9))
 a=p+off+(16 if off==26 else 14);hs=[]
 for _ in range(arity):
  t,i,neg,x=struct.unpack_from('<HHII',b,a);assert 0x8000<=t<0xffff and neg==0xffffffff and x==0
  hs.append([t,i]);a+=12
 return a+(0,40,6)[arity-1],k,u,f,hs,off

def group(b,pos,n,remaining):
 if not remaining:
  yield pos,[]
  return
 try:q,k,u,f,H,o=read(b,pos,n)
 except (AssertionError,ValueError,struct.error):return
 for end in (q,q+4):
  if end!=q and b[q:end]!=END:continue
  for p,T in group(b,end,n,remaining-1):
   yield p,[[pos,end,k,u,f,H,end-q,o],*T]

def ends_at_trailer(b,p):
 return b[p:p+12]==bytes(12) and 0x8000<=u16(b,p+12)<0xffff


def point_geometry(b,S,R):
 _,_,pts,ls,_,_=S
 XY=[struct.unpack_from('<2d',b,q[3]+2) for q in pts]
 L=[struct.unpack_from('<2H',b,q[3]) for q in ls]
 result=[]
 for p,z,k,u,f,H,x,o in R:
  a,c=[v[1] for v in H]
  err=None;mode=None;other=None
  if k==9 and H[0][0]==H[1][0] and max(a,c)<len(XY):
   err=math.dist(XY[a],XY[c]);mode='pointCoincidence'
   if max(a,c)<len(L) and max(*L[a],*L[c])<len(XY):
    aa,cc=[[XY[i] for i in L[j]] for j in [a,c]]
    other=abs(math.dist(*aa)-math.dist(*cc))
  elif k==14 and H[0][0]==H[1][0] and max(a,c)<len(L):
   if max(*L[a],*L[c])<len(XY):
    aa,cc=[[XY[i] for i in L[j]] for j in [a,c]]
    lengths=[math.dist(*aa),math.dist(*cc)]
    if min(lengths)>1e-9:
     err=abs(lengths[0]-lengths[1]);mode='lineLengthEquality'
     if max(a,c)<len(XY):other=math.dist(XY[a],XY[c])
  result.append([p,z,k,u,f,H,x,o,mode,err,other])
 return result


C=Counter();R=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8]; c=f['version']
 if c not in (18000,19000):continue
 C['files']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  C['streams']+=1
  b=s['data'];i=s['id']
  try:
   B=list(arrays(b,c));extra,_=recover(b,c,B)
  except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):continue
  A=sorted(B+[x[0] for x in extra],key=lambda q:q[0])
  for S in A:
   a,z,*_=S
   if b[z:z+38]!=bytes(38):continue
   C['zeroDimensionSketches']+=1
   p=z+38
   try:
    n=u16(b,p);assert 0<=n<=80;p+=2
    for _ in range(n):p,*_=relation(b,p,c,1)
    n=u16(b,p)
    if not 1<=n<=30:continue
   except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):continue
   countAt=p
   try:
    p+=2
    for _ in range(n):p,*_=relation(b,p,c,2)
    if ends_at_trailer(b,p):continue
   except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):pass
   C['oldReaderMisses']+=1
   opts=[(end,rs) for end,rs in group(b,countAt+2,2,n) if ends_at_trailer(b,end) and any(q[6] or q[3]==3 for q in rs)]
   if len(opts)!=1:continue
   end,rs=opts[0]
   for delta in (-2,2):
    assert not any(e==end for e,_ in group(b,countAt+2+delta,2,n))
   G=point_geometry(b,S,rs)
   counts=Counter()
   for p,q,k,u,flag,H,x,o,mode,err,other in G:
    counts['dispatch3']+=u==3
    counts['extraSentinel']+=x==4
    if mode:
     counts[mode+'Checked']+=1
     counts[mode+'Match']+=err<=1e-9
     if other is not None:
      counts[mode+'TypeSwapChecked']+=1
      counts[mode+'TypeSwapMatch']+=other<=1e-9
     if mode=='pointCoincidence':
      counts[f'pointCoincidenceFlag{flag}Checked']+=1
      counts[f'pointCoincidenceFlag{flag}Match']+=err<=1e-9
   C.update(counts);C['closedAlternative']+=1
   R.append(dict(file=f['sha'],version=c,stream=i,sketch=a,group=countAt,end=end,checks=G,counts=counts))
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda r:(r['file'],r['stream'],r['group']))),sort_keys=True))
