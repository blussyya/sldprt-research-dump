"""Compare copied circle envelopes with keyed sketch geometry."""
from collections import Counter,defaultdict
from pathlib import Path
import math,json,struct,sys
S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f'EXP{n}')for n in (183,192,203,567)]
from standalone_topology_prefixes import PAIR,prefix
from arrays import arrays,inputs
from virtual import recover
from feature_nodes import candidates,features_tag,xml

def U(b,a):return struct.unpack_from('<I',b,a)[0]
def H(b,a):return struct.unpack_from('<H',b,a)[0]
def tag(b,a):return 0x8000<=H(b,a)<0xffff
def matrix(b,h):
 if b[h-1]!=1:return None
 v=struct.unpack_from('<13d',b,h)
 if v[-1]!=1 or not all(map(math.isfinite,v)):return None
 R=[v[i:i+3]for i in (0,3,6)]
 if not all(abs(sum(a*b for a,b in zip(x,y))-(i==j))<=1e-12 for i,x in enumerate(R)for j,y in enumerate(R)):return None
 return R,v[9:12]

def transform(p,F):
 R,t=F
 a=[x-y for x,y in zip(p,t)]
 return tuple(sum(x*y for x,y in zip(r,a))for r in R)

def read(b,c,a,z):
 if not tag(b,a-16)or not tag(b,a-12)or U(b,a+16)!=c or H(b,a+24)!=1 or not tag(b,a+26)or U(b,a+28)!=1:return None
 try:P=struct.unpack_from('<4d',b,a+32)
 except struct.error:return None
 if not all(map(math.isfinite,P)) or math.hypot(*P[:3])>10 or not 1e-9<P[-1]<10 or U(b,a+64)!=1:
  return None
 return U(b,a-8),U(b,a),P[:3],P[-1]

def geometry(b,X):
 V=[(*struct.unpack_from('<2d',b,r[3]+2),0.0)for r in X[2]]
 R=[]
 for key,Q in (('line',X[3]),('arc',X[4])):
  for j,(_,p,q,v,*_)in enumerate(Q):
   p0,sec=struct.unpack_from('<II',b,p)
   ids=list(struct.unpack_from('<HH',b,v))
   if key=='arc':ids.append(H(b,q))
   if max(ids)>=len(V):continue
   R.append((key,j,p0,sec,[V[i]for i in ids]))
 return V,R

def read_form(b,c,a,z):
 if a<16 or a+72>z or not prefix(b,z+2):
  return None
 u=read(b,c,a,z)
 if u is None or b[a+4:a+16]!=bytes(12) or b[a+20:a+24]!=bytes(4):
  return None
 if not (0<H(b,a-10)<0x7fff and U(b,a-4)>0 and u[1]>0):
  return None
 return u

def endpoint_pick(b,c,P,r,F,B):
 v=[transform(p,F)for p in B]if F else B
 dist=[math.dist(P,x)for x in v]
 l=math.dist(v[0],v[2])
 closure=math.dist(v[0],v[1])
 models=[abs(r-q)for q in (2*math.sqrt(2)*l,l,2*l,closure,math.pi*2*l)]
 return dist,models,closure

def find(root,maps,out,aux):
 C=Counter(); O=[]; debug=[];seen=set()
 for f in inputs(root,maps):
  h,c=f['sha'],f['version']
  if h in seen or c<7000:continue
  seen.add(h);C['files']+=1
  S={q['type']:q for q in f['streams']}
  K={(int(q.get('id')),q.get('Name')):q.tag for q in xml(S.get('KeyWords')or S.get('KeyWords__ZLB'))if q.get('id')and q.get('Name')}
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   b,i=s['data'],s['id'];C['streams']+=1
   A=[]
   for m in PAIR.finditer(b):
    z=m.start()-22
    for w in (94,100):
     if q:=read_form(b,c,z-w,z):A.append((z-w,z,q))
   if not A:continue
   try:
    W=[(a,z,j,K[j,n])for a,z,j,n in candidates(b,features_tag(b))if(j,n)in K]
    X=list(arrays(b,c));Y,_=recover(b,c,X);X+=[q[0]for q in Y]
   except (ValueError,AssertionError,IndexError,struct.error,UnicodeError):
    C['unreadableStreams']+=1
    continue
   F={j:(a,z,W[k+1][0]if k+1<len(W)else len(b),typ)for k,(a,z,j,typ)in enumerate(W)}
   for a,z,(j,k,P,r) in A:
    C['framed']+=1
    if j not in F or F[j][-1]!='Sketch':
     C['noOwnerSketch']+=1
     continue
    w0,w1,w2,_=F[j]
    Q=[(p,M)for p in range(w1,w2-103) if (M:=matrix(b,p))is not None]
    distinct={M:p for p,M in [(p,(tuple(R),t))for p,(R,t)in Q]}
    matchFrames=[(p,M)for M,p in distinct.items()]
    AA=[V for V in X if w1<=V[0]and V[1]<=w2]
    C['withOneArray']+=len(AA)==1
    C['uniqueFrame']+=len(matchFrames)==1
    if len(AA)!=1 or len(matchFrames)!=1:continue
    XS,ranges=geometry(b,AA[0]);p,M=matchFrames[0]
    J=[x for x in ranges if x[:1]==('arc',)and x[2]==k]
    B=[x for x in ranges if x[:1]==('arc',)and x[3]==k and x[2]!=k]
    C['scopeWithUniqueArc']+=len(J)==1
    C['secondaryArcCandidates']+=bool(B)
    if len(J)!=1:continue
    _,slot,p0,sec,geom=J[0]
    d,e,closure=endpoint_pick(b,c,P,r,M,geom)
    desc=next((nm for nm,x in zip(('start','end','center'),d)if x<=1e-9),None)
    C['point']+=desc is not None
    C['diagonal']+=e[0]<=1e-9
    C['both']+=desc is not None and e[0]<=1e-9
    C['closed']+=closure<=1e-9
    C['bothClosed']+=desc is not None and e[0]<=1e-9 and closure<=1e-9
    C['samePositionWithoutFrame']+=min(math.dist(P,V)for V in geom)<=1e-9
    secondary=0
    for _,_,_,_,G in B:
     x,y,_=endpoint_pick(b,c,P,r,M,G)
     secondary+=min(x)<=1e-9 and y[0]<=1e-9
    C['secondaryBoth']+=secondary
    priorKey=0
    for _,_,p0alt,_,G in ranges:
     if len(G)!=3 or p0alt not in (k-1,k+1):continue
     x,y,_=endpoint_pick(b,c,P,r,M,G)
     priorKey+=min(x)<=1e-9 and y[0]<=1e-9
    C['neighborBoth']+=priorKey
    shifted=0
    for d0 in (-4,-2,2,4):
     shifted+=read_form(b,c,a+d0,z) is not None
    C['shiftedLayout']+=shifted
    O.append(dict(file=h,stream=i,code=c,at=a,end=z,owner=j,arc=slot,key=k,secondaryKey=sec,array=AA[0][0],frame=p,
                  frameCopies=len(Q),position=desc,positionResidualMetres=min(d),diagonalResidualMetres=e[0],radiusMetres=e[1],
                  diameterResidualMetres=e[2],chordMetres=e[3],circumferenceMetres=e[4],closureMetres=closure,
                  alternateColumnBoth=secondary,neighborBoth=priorKey,shiftedLayout=shifted))
    if desc and e[0]<=1e-9:debug.append([h,i,c,a,z,j,slot,desc,P,r,[transform(x,M)for x in geom], [row[2] for row in M[0]]])
 out.write_text(json.dumps(dict(counts=C,rows=sorted(O,key=lambda r:(r['file'],r['stream'],r['at']))),separators=(',',':'),sort_keys=True)+'\n')
 if str(aux) != "-": aux.write_text(json.dumps(debug,separators=(',',':'))+'\n')
 print(C)

if __name__=='__main__':find(*map(Path,sys.argv[1:]))
