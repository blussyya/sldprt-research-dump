"""EXP-430. Close additional sketch chains using later segment lists."""
import gzip,hashlib,json,collections,sys,struct
from pathlib import Path
from bisect import bisect_left
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,184,192,213,406,424)]
from chains import CHAIN,records,closed,entities
from arrays import inputs,arrays,u16,u32
from virtual import recover
from later import extra
from broader_sketch_arrays import broad
from extended_point_records import broad as extended
def eps(b,code,r):
 a,z,pts,l,arcs,_=r
 A,I=entities(b,r)
 try: tail=extra(b,z,code) if b[z:z+30]!=bytes(30) else []
 except (AssertionError,ValueError,IndexError,struct.error):tail=[]
 for _,p,_,data,*_ in tail:
  x,y=struct.unpack_from('<2H',b,data)
  if max(x,y)>=len(pts):continue
  A[u32(b,p)].append((x,y));I[u32(b,p+4)].append((x,y))
 return A,I
def ordered(b,code,case):
 base=list(arrays(b,code))
 rescued,_=recover(b,code,base)
 plans=[(a,z,pts,lines,arcs,ds,'old') for a,z,pts,lines,arcs,ds in [*base,*(r for r,_,_ in rescued)]]
 if case=='original':return plans
 used={(r[0],r[1]) for r in plans}
 for T,detector in (('broader',broad),('extended',extended)):
  for a,z,pts,(lines,arcs) in detector(b,code):
   if (a,z) in used or T=='extended' and not any(r[0]=='x' for r in pts):continue
   if any(max(struct.unpack_from('<2H',b,r[3]))>=len(pts) for r in lines+arcs):continue
   plans.append((a,z,pts,lines,arcs,False,T));used.add((a,z))
 return plans
def read(b,c,mode,tails):
 plans=sorted(ordered(b,c,mode),key=lambda r:r[1]);ends=[r[1] for r in plans]
 indices=[(entities if mode=='original' else lambda b,x:eps(b,c,x))(b,r[:6]) for r in plans]
 links={}
 for t,z,ordinal,kind,choices in tails:
  out=[]
  for a,p,tag,ids in choices:
   j=bisect_left(ends,a)-1
   if j<0:continue
   by_p,by_id=indices[j]
   if closed(ids,by_p) is True:out.append((a,p,z,plans[j][0],plans[j][-1],ids,closed(ids,by_id) is True))
  if len(out)==1:links[t]=out[0]
 return links
root,maps,outfile=map(Path,sys.argv[1:]);stats=collections.Counter();new=[];seen=set()
for f in inputs(root,maps):
 c=f['version'];d=f['sha']
 if d in seen:continue
 seen.add(d)
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data'];a=b.find(CHAIN)
  if a<0 or b.count(CHAIN)!=1:continue
  tails=list(records(b,a))
  A=read(b,c,'original',tails);B=read(b,c,'extension',tails)
  stats['old']+=len(A);stats['extended']+=len(B);stats['missedOld']+=len(set(A)-set(B))
  stats['differentOld']=stats['differentOld']+sum(A[t][:4]!=B[t][:4] for t in A.keys()&B.keys())
  for t,val in B.items():
   if t in A:continue
   stats['new.'+val[4]]+=1;stats['newIDsAlsoClose']+=val[-1]
   a,p,z,owner,kind,ids,same=val
   stats['memberEntries']+=len(ids)
   stats['boundedBytes']+=z-a
   new.append([d,s['id'],c,a,p,t,z,owner,kind,len(ids),same])
raw=json.dumps(sorted(new),separators=(',',':')).encode()
outfile.write_bytes(gzip.compress(raw,mtime=0))
print(json.dumps(dict(counts=stats,byCode=collections.Counter(r[2] for r in new),
                      rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))
