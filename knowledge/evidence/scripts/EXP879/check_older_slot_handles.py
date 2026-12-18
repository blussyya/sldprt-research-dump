"""Read older short and long slot handles, then check the six geometry roles."""
from pathlib import Path
import sys,re,struct,collections,math,json
P=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,195)]
from parameters import candidates,features_tag,inputs,keyword
from arrays import arrays,u16,u32
from virtual import recover
M=re.compile(rb'\xff\xff(?:\x07|\x1f)\x00(?:\x01|\x03)\xff{8}\x00\x00\x80\xbf')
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

def handles(b,q,width):
 if q+6*width>len(b):return None
 H=[struct.unpack_from('<HHI'+('I'if width==12 else ''),b,q+width*j)for j in range(6)]
 if not all(0x8000<=v[0]<0xffff and v[2]==0xffffffff and (width==8 or v[3]==0)for v in H):return None
 t=[q[0]for q in H]
 if t[0]!=t[2] or t[0]!=t[3] or t[4]!=t[5] or len({t[0],t[1],t[4]})!=3:return None
 return H

old=json.load(open(sys.argv[3]))['rows'];oldset={(r['file'],r['stream'],r['start'])for r in old}
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version'];C['files']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  C['streams']+=1;b=s['data'];i=s['id']; hits=[];had=set();width=8 if c<7000 else 12
  for m in M.finditer(b):
   a=m.start()
   if (d,i,a) in oldset:continue
   for widthOfPrefix in (64,72):
    q=a+widthOfPrefix
    H=handles(b,q,width)
    if H is None:continue
    hits.append((a,q,H,m[0].hex()));had.add(a)
  if not hits:continue
  C['shapeCandidates']+=len(hits);C['markers']+=len(had)
  try:
   roles,fallback=indexed_features(f,b);R=list(arrays(b,c));E,_=recover(b,c,R);R=sorted(R+[q[0]for q in E])
  except (ValueError,IndexError,AssertionError,struct.error,UnicodeError)as err:
   C['sketchDecodeFailed']+=len(hits);continue
  for a,q,H,mark in hits:
   owner=next((z for z in reversed(roles)if z[0]<a),None);prior=[r for r in R if r[1]<a and owner and owner[0]<r[0]]
   if not prior:C['noOwner']+=1;continue
   geom0=geom(b,prior[-1],H)
   if geom0 is None:C['slotsOutOfRange']+=1;continue
   g=geom0
   ks=('centerline','pointToMid','joins','radiiMismatch','chordMidpoint','sideLength','tangent')
   if g['span']<=T or not all(g[k]<T for k in ks):C['notSlotGeometry']+=1;continue
   assert q-a==(64 if c<11000 else 72)
   assert handles(b,q,20-width) is None
   assert handles(b,a+(136-(q-a)),width) is None
   C['wrongWidthRejected']+=1;C['otherPrefixRejected']+=1
   variants=[]
   for d0 in (-1,1):
    J=list(H);k,l,*sentinel=H[-1]
    if l+d0<0:continue
    J[-1]=(k,l+d0,*sentinel)
    G=geom(b,prior[-1],J)
    if G is not None:
     err=max(G[k]for k in ks);variants.append([d0,err]);C['shiftedCapChecks']+=1;C['shiftedCapMatches']+=err<=T
   C['exactSlots']+=1
   A.append(dict(file=d,version=c,stream=i,marker=mark,markerAt=a,literal=b[a-22:a-8]==S,sketch=prior[-1][0],
                 owner=owner[2],firstHandle=q,width=width,geometry=g,handles=[v[:2]for v in H],shiftedCaps=variants))
assert len({(q['file'],q['stream'],q['markerAt'])for q in A})==len(A)
print(json.dumps(dict(counts=C,rows=sorted(A,key=lambda r:(r['file'],r['stream'],r['markerAt'])))))
