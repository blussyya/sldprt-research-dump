from pathlib import Path
import sys,re,struct,collections,math,json
P=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,195)]
from parameters import candidates,features_tag,inputs,keyword
from arrays import arrays,u16,u32
from virtual import recover
M=bytes.fromhex('ffff1f0003ffffffffffffffff000080bf')
S=b'\xff\xff\x01\x00\x08\x00sgSlot_c'
T=1e-9
A=[];C=collections.Counter()

def line_pair(U,V):
 return min(max(math.dist(U[0],V[0]),math.dist(U[1],V[1])),max(math.dist(U[0],V[1]),math.dist(U[1],V[0])))

def geom(b,r,H):
 a,z,ps,ls,arcs,_=r
 P=[struct.unpack_from('<2d',b,q[3]+2) for q in ps]
 u,i,j,k,l,m=[q[1] for q in H]
 if max(u,j,k)>=len(ls) or i>=len(P) or max(l,m)>=len(arcs):return None
 L=[struct.unpack_from('<2H',b,ls[n][3]) for n in (u,j,k)]
 R=[(u16(b,arcs[n][2]),*struct.unpack_from('<2H',b,arcs[n][3])) for n in (l,m)]
 if max(t for h in L+R for t in h)>=len(P):return None
 center=[P[h[0]] for h in R];end=[[P[x]for x in h[1:]]for h in R]
 mids=[tuple((p+q)/2 for p,q in zip(*g)) for g in end];radii=[math.dist(C,E) for C,I in zip(center,end) for E in I]
 chain=[P[t]for t in L[0]]
 plen=math.dist(*center);width=2*sum(radii)/len(radii)
 thismid=tuple((p+q)/2 for p,q in zip(*center));mid=math.dist(P[i],thismid)
 diff=[y-x for x,y in zip(*center)]
 D=(tuple(diff[j]/plen for j in (0,1))) if plen>T else (0,0)
 sides=[[P[t]for t in h] for h in L[1:]]

 spanerr=max(abs(math.dist(*p)-plen)for p in sides)
 tangent=max(abs(sum((x-y)*d for x,y,d in zip(e,c,D)))for c,L in zip(center,end) for e in L)
 joins=min(max(line_pair(sides[0],[end[0][0],end[1][j]]),line_pair(sides[1],[end[0][1],end[1][1-j]]))for j in (0,1))
 joins=min(joins,min(max(line_pair(sides[1],[end[0][0],end[1][j]]),line_pair(sides[0],[end[0][1],end[1][1-j]]))for j in (0,1)))
 radial=max(radii)-min(radii)
 return dict(centerline=line_pair(center,chain),pointToMid=mid,pointToNear=min(math.dist(P[i],q)for q in center),
             pointToStarts=min(math.dist(P[i],q)for g in end for q in g),joins=joins,radiiMismatch=radial,
             chordMidpoint=max(math.dist(c,m)for c,m in zip(center,mids)),span=plen,width=width,
             sideLength=spanerr,tangent=tangent)

def indexed_features(f,b):
 try:
  return list(candidates(b,features_tag(b))),None
 except AssertionError:
  pass
 w=next(s for s in f['streams'] if s['type'].startswith('KeyWords'))
 names,_=keyword(w)
 tags={u16(b,m.start()-2)for m in re.finditer(rb'\xff\xfe\xff',b)if m.start()>=2}
 ranked=[]
 for tag in tags:
  if not 0x8000<=tag<0xffff:continue
  rows=[q for q in candidates(b,tag)if (q[2],q[3])in names]
  count=len(set((q[2],q[3])for q in rows))
  if count:ranked.append((count,tag,rows))
 ranked.sort(reverse=True)
 assert ranked and ranked[0][0]>=10 and (len(ranked)==1 or ranked[0][0]>ranked[1][0])
 count,tag,rows=ranked[0]
 return rows,[tag,count]

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version'];C['files']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  C['streams']+=1; b=s['data'];i=s['id'];hits=[]
  for m in re.finditer(re.escape(M),b):
   a=m.start();q=a+72
   if q+72>len(b):continue
   H=[struct.unpack_from('<HHII',b,q+12*j)for j in range(6)]
   if not all(0x8000<=t<0xffff and m==0xffffffff and z==0 for t,n,m,z in H):continue
   t=[q[0]for q in H]
   if t[0]!=t[2] or t[0]!=t[3] or t[4]!=t[5] or len({t[0],t[1],t[4]})!=3:continue
   hits.append((a,H))
  if not hits:continue
  C['shapeHits']+=len(hits)
  try:
   roles,fallback=indexed_features(f,b)
   if fallback:C['keywordTaggedStreams']+=1
   R=list(arrays(b,c));E,_=recover(b,c,R);R=sorted(R+[q[0]for q in E])
  except (ValueError,IndexError,AssertionError,struct.error,UnicodeError) as error:
   for a,H in hits:A.append(dict(file=d,version=c,stream=i,start=a,reason='sketch decode failed',error=type(error).__name__))
   continue
  for a,H in hits:
   owner=next((q for q in reversed(roles) if q[0]<a),None)
   prior=[r for r in R if r[1]<a and owner and owner[0]<r[0]]
   if not prior:
    A.append(dict(file=d,version=c,stream=i,start=a,owner=owner,reason='no owning sketch',names=H));continue
   r=prior[-1];g=geom(b,r,H)
   if g is None:
    A.append(dict(file=d,version=c,stream=i,start=a,owner=owner,sketch=r[0],reason='out of range',names=H));continue
   C['supportedHandles']+=1
   ks=['centerline','pointToMid','joins','radiiMismatch','chordMidpoint','sideLength','tangent']
   match=all(g[k]<T for k in ks) and g['span']>T and g['width']>T
   assert match
   assert g['pointToNear']>T and g['pointToStarts']>T
   wrong=[]
   for delta in (-1,1):
    H0=list(H);t,n,m,z=H0[5];H0[5]=(t,n+delta,m,z)
    if n+delta<0:continue
    x=geom(b,r,H0)
    if x is not None:
     C['shiftedCapChecks']+=1
     err=max(x[k] for k in ks)
     C['shiftedCapMatches']+=err<=T
     wrong.append([delta,err])
   geomEnd=a+144
   literal=b[a-22:a-8]==S
   ordinal=u32(b,a-4)
   C['literalSlotClass']+=literal
   C['geometricSlots']+=match
   A.append(dict(file=d,version=c,stream=i,start=a,owner=owner[2],sketch=r[0],match=match,
                 handles=[q[:2] for q in H],geometry=g,shiftedCaps=wrong,geomEnd=geomEnd,
                 literalSlotClass=literal,precedingWord=ordinal,keywordFallback=fallback))
assert len(A)==C['shapeHits']
print(json.dumps(dict(counts=C,rows=sorted(A,key=lambda q:(q['file'],q['stream'],q['start']))),sort_keys=True))
