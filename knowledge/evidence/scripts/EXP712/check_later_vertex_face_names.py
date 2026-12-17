"""Check the later vertex naming roles against source contours and native faces."""
from collections import Counter,defaultdict
import itertools,json,math,sys
T=1e-9

def read(p):return json.load(open(p))

def near(a,b):
 return math.hypot(*(x-y for x,y in zip(a,b)))<=T

def eq(a,b):
 return len(a)==len(b) and all(sum(near(x,y) for y in b)==1 for x in a)

def unique(rows):
 out=[]
 for row in rows:
  if not any(near(row,x) for x in out):out.append(row)
 return out

J={(d,i,c,at):r for r in read(sys.argv[1])['rows'] for d,i,c,at in [r[:4]]}
F=defaultdict(list)
for r in read(sys.argv[2])['stars']:
 F[tuple(r[:4])].append(r)
P={}
for r in read(sys.argv[3])['vertices']:
 profile,extrusion=r[12]
 P[r[0],r[1],extrusion[2]]=profile,extrusion
C=Counter();out=[];B=Counter()
for k,r in sorted(J.items()):
 d,i,c,at=k
 _,_,_,_,long,roles,ref,owner,sec,*_=r
 if (d,c,owner) not in P:continue
 pro,ex=P[d,c,owner]
 assert pro[0]=='moProfileFeature_c' and ex[0]=='moExtrusion_c'
 assert ex[8][0][2]==pro[1] and ex[2]==owner
 assert pro[10]['planeFeature']==3
 C['exactExtrusionChild']+=1
 M=pro[10]['rotation'];t=pro[10].get('offset') or [0,0,0]
 pp=[tuple(M[k][0]*x+M[k][1]*y+t[k] for k in (0,2)) for _,x,y in pro[10]['points']]
 lines=[(ident,u,v,p) for ident,u,v,p in pro[10]['lines'] if ident>0 and p in pro[10]['chain'][0]]
 span=unique(pp[k] for _,u,v,_ in lines for k in (u,v))
 for native in F[k]:
  _,_,_,_,phase,stage,body,vertex,vertexID,local,number,faces=native
  if phase=='final':continue
  if len(faces)!=3 or any(x[2] is None for x in faces):continue
  C['starCompared']+=1
  encoded=[(role,p) for role,p in roles]
  decoded=[]
  positive=False
  swappedFields=0
  wrongId=0
  xShift=0
  for fid,ty,label,support,verts,origin in faces:
   xy=unique((x,z) for x,y,z in verts)
   if label in ('Y-','Y+'):
    if not eq(span,xy):continue
    p=0 if abs(origin[1]-t[1])<=T else 1
    decoded.append((True,p,label,fid,0))
    positive=label=='Y+' and p==1
    xShift+=eq(span,[(x+1e-6,z) for x,z in xy])
   else:
    found=[(p,ident) for ident,u,v,p in lines if eq([pp[u],pp[v]],xy)]
    xShift+=any(eq([pp[u],pp[v]],[(x+1e-6,z) for x,z in xy]) for ident,u,v,p in lines)
    if len(found)==1:
     p0,ident=found[0]
     decoded.append((False,p0,label,fid,ident))
  compare={(role,p) for role,p,*_ in decoded}
  need=set(encoded)
  ok=len(decoded)==3 and compare==need
  C['exactFaceRoleAndP']+=ok
  C['capOnPositiveYFar']+=positive
  C['shiftedProjectionMatches']+=xShift
  for role,p,label,fid,ident in decoded:
   if role:continue
   B[c,p,label]+=1
   if p==8:
    C['sideP8']+=1
    C['sideP8AtZMaximum']+=label=='Z+'
    C['sideP8AsP3WouldStillMatch']+=(False,3) in compare
  C['crossRoleNumericCollision']+=len({p for role,p in encoded})<len(encoded)
  out.append([*k,owner,pro[2],phase,stage,body,vertexID,roles,decoded,ok])
print(json.dumps(dict(counts=C,bySide=[[*k,n] for k,n in sorted(B.items())],rows=sorted(out)),indent=2,sort_keys=True))
