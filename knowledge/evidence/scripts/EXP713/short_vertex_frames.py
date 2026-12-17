"""Read a bounded short wrapped vertex without using archive indices."""
from bisect import bisect_right
from collections import Counter
import json,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192,203,226,268,312,567)]
from arrays import inputs,arrays,u16
from virtual import recover
from feature_nodes import candidates,features_tag,xml
from vertex_wrapper_spans import VERTEX,prefix,SENTINELS
from face_poses import FACE,pose
from topology_naming_rows import naming

C=Counter(); by=Counter(); rows=[]; points=[]
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
ROW=struct.Struct('<HHHHiII')
NAME=bytes.fromhex('fffeff06')+'Vertex'.encode('utf-16le')
SHORT=bytes.fromhex('c7cfffffc7cfffff')
END_WIDTH={9000:16,10000:20,11000:20,14000:24}
def wide(c):
 return 43 if c<=10000 else 67 if c==11000 else 75 if c==12000 else 79 if c<=16000 else 83
def high(tag):
 return 0x8000<=tag<0xfffe

def trio(b,j,long_at,limit):
 out=[];k=j
 for i in range(3):
  a,ctx,link,ref,ident,stamp,word=ROW.unpack_from(b,k)
  if not (high(a) and ctx==0 and high(link) and 0<ref<0x7fff
          and 0<ident<1000000 and 700000000<=stamp<=2000000000 and 0<=word<=1024):
   return
  out.append([a,link,ref,ident,stamp,word,i==long_at])
  k+=20
  if i==long_at:
   if b[k:k+4]!=bytes(4):return
   k+=4
 if k!=limit or any(r[1:5]!=out[0][1:5] for r in out):return
 h=[r[0] for r in out if not r[-1]]
 if h[0]!=h[1] or h[0]==out[long_at][0]:return
 return out

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 if c not in END_WIDTH:continue
 key=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 nm={(int(q.get('id')),q.get('Name')):q.tag for q in xml(key) if q.get('id') and q.get('Name')}
 for s in f['streams']:
  b,i=s['data'],s['id']
  if s['type']!='Config-N-ResolvedFeatures' or SENTINELS not in b:continue
  P0=[]
  for m in re.finditer(re.escape(SENTINELS),b):
   p=m.start()-20
   if p<wide(c)+7 or not prefix(b,p):continue
   q=p-wide(c)-7
   if not (high(u16(b,q)) and high(u16(b,q+2)) and u16(b,q+4)==2
           and b[p-3]==0 and high(u16(b,p-2))):continue
   C['guardedShortComponent']+=1
   C['guardedTopologyKind.'+str(struct.unpack_from('<I',b,p+8)[0])]+=1
   j=p+38;n=j+64;t=n+END_WIDTH[c];e=t+52+len(NAME)
   if e>len(b) or b[n:t]!=bytes(t-n) or b[t:t+2]!=bytes(2) or b[t+18:t+26]!=SHORT or b[t+52:e]!=NAME:continue
   av=struct.unpack_from('<I',b,t+30)[0]
   if av not in (9000,c):continue
   heads=[(i,z) for i in range(3) if (z:=trio(b,j,i,n)) is not None]
   if len(heads)!=1:continue
   C['fullThreeRowTail']+=1
   C['fullTopologyKind.'+str(struct.unpack_from('<I',b,p+8)[0])]+=1
   long,h=heads[0]
   P0.append([q,p,j,n,t,e,long,h,av])
  if not P0:continue
  try:
   A=list(arrays(b,c));more,_=recover(b,c,A);A=sorted(A+[r[0] for r in more],key=lambda r:r[0])
   nodes=sorted((p,k,nm[k,n]) for p,_,k,n in candidates(b,features_tag(b)) if (k,n) in nm)
  except BAD:continue
  ix=[r[0] for r in A]
  faces=[]
  for m in re.finditer(re.escape(FACE),b):
   try:
    o,n,_,R,_,v,z=pose(b,m.end())
    if abs(sum(x*x for x in n)-1)>1e-12:continue
    faces.append((m.start(),z,o,n,R,v))
   except BAD:continue
  for q,p,j,n,t,e,long,h,av in P0:
   own=h[0][3]
   named=next((a for a in reversed(nodes) if a[0]<q and a[1]==own),None)
   C['hasEarlierSourceFeature']+=named is not None
   x=bisect_right(ix,q)-1
   if x<0:continue
   a,z,items,*_=A[x]
   L=[(k,r) for k,r in enumerate(items) if r[1]+43<=q<r[4] and r[4]==e]
   if len(L)!=1:continue
   k,r=L[0];off=r[3]+2
   C['exactCountedPoint']+=1
   C['expectedF64AfterParent']+=off-e==(21 if c<11000 else 29)
   before=A[x-1][1] if x else 0;after=A[x+1][0] if x+1<len(A) else len(b)
   local=[v for v in faces if before<=v[0]<=after]
   C['singleAdjacentPlane']+=len(local)==1
   by[c,long,tuple(z[-2] for z in h)]+=1
   rows.append([d[:8],i,c,a,z,q,p,j,n,t,e,long,[[
       r[5],bool(r[-1])] for r in h],own,h[0][2],av,off,k,named,len(local)])
   points.append([d,i,c,s['name'],a,z,p,k,off,struct.unpack_from('<2d',b,off),h[0][1:5],local])
print(json.dumps(dict(counts=C,forms=[[*k,n] for k,n in by.most_common()],rows=sorted(rows),pointRows=sorted(points)),indent=2,sort_keys=True))
