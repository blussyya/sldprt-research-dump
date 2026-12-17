"""EXP-501. Read counted relation lists with type-7, form-3 pairs."""
from pathlib import Path
from collections import Counter
import json,math,re,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,192,193)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from relations import relation
MARK=re.compile(re.escape(struct.pack('<IHH',7,3,1)))
F=bytes([255])*4

def special(b,p):
 assert b[p+8:p+12]==F
 hits=[x for x in (28,29) if MARK.match(b,p+x)]
 assert len(hits)==1
 off=hits[0];h=p+off+14
 assert b[p+off+8:h]==bytes(6)
 hs=[]
 for _ in range(2):
  tag,s,i,j=struct.unpack_from('<HHiI',b,h)
  assert 0x8000<=tag<65535 and i==-1 and j==0
  h+=12;hs.append([tag,s,None])
 assert b[h:h+16]==bytes(8)+F*2
 return h+40,hs,off

def group(b,p,targets,code):
 start=p
 groups=[]
 for k in (1,2,3):
  n=u16(b,p)
  if n>1500:return
  p+=2;rows=[]
  for _ in range(n):
   a=p
   try:
    if k==2 and a in targets:
     q,hs,off=targets[a];ty=7
    else:
     q,ty,off,hs=relation(b,a,code,k)
   except (AssertionError,struct.error,UnicodeError,ValueError,IndexError):
    return
   rows.append([a,q,ty,off,hs,a in targets and k==2]);p=q
  groups.append(rows)
 if not any(r[-1] for r in groups[1]):return
 return start,p,groups

def geometry(b,row,relations):
 c=Counter()
 if row is None:return c
 _,_,pts,lines,_,_=row
 X=[struct.unpack_from('<2d',b,p[3]+2) for p in pts]
 def vector(slot):
  if slot>=len(lines):return
  _,_,_,p,f,_=lines[slot]
  if u32(b,f)&1:return
  a,z=struct.unpack_from('<2H',b,p)
  if max(a,z)>=len(X):return
  dx,dy=(X[z][i]-X[a][i] for i in (0,1));L=math.hypot(dx,dy)
  return (dx/L,dy/L) if L else None
 for a,z,k,o,h,variant in relations:
  if not variant:continue
  u,v=(vector(x[1]) for x in h)
  if u is not None and v is not None:
   c['parallelType7Compared']+=1
   c['parallelType7Matched']+=abs(u[0]*v[1]-u[1]*v[0])<=1e-9
   v=vector(h[1][1]+1)
   if v is not None:
    c['parallelType7ShiftCompared']+=1
    c['parallelType7ShiftMatched']+=abs(u[0]*v[1]-u[1]*v[0])<=1e-9
 return c

def main(root,maps):
 t=Counter();rows=[]
 for f in inputs(root,maps):
  d,code=f['sha'][:8],f['version']
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   b=s['data'];i=s['id'];targets={}
   for m in MARK.finditer(b):
    for off in (28,29):
     a=m.start()-off
     if a<2:continue
     try:q,h,o=special(b,a)
     except (AssertionError,struct.error,IndexError):continue
     targets[a]=(q,h,o)
   if not targets:continue
   t['archivesWithSpecialRows']+=1;t['specialRowsLocated']+=len(targets)
   # A first group can be nonempty, or the second count can immediately follow a zero first count.
   tested=set()
   for a in targets:
    lo=max(0,a-18000)
    for m in re.finditer(rb'(?=\xff\xff\xff\xff)',b[lo:a+12]):
     p=lo+m.start()-8
     if p>=4 and 1<=u16(b,p-2)<=1500:tested.add(p-2)
     if p>=4 and u16(b,p-4)==0 and 1<=u16(b,p-2)<=1500:tested.add(p-4)
   found=[]
   for p in sorted(tested):
    if not (r:=group(b,p,targets,code)):continue
    found.append(r)
   chosen=[]
   for r in sorted(found,key=lambda x:(x[0],-x[1])):
    if chosen and r[0]<chosen[-1][1]:continue
    chosen.append(r)
   if not chosen:continue
   norm=list(arrays(b,code)); new,_=recover(b,code,norm)
   candidates=sorted(norm+[x[0] for x in new],key=lambda r:r[1])
   for a,z,gs in chosen:
    t['groupsWithTwoVariantRows']+=sum(x[-1] for x in gs[1])==2
    t['shiftedCountLayoutMatches']+=sum(group(b,a+d,targets,code) is not None for d in (-2,2))
    best=next((r for r in reversed(candidates) if r[1]<a),None)
    extra=geometry(b,best,gs[1])
    t.update(extra)
    t['groups']+=1;t['bytes']+=z-a;t['specialRows']+=sum(x[-1] for x in gs[1])
    for k,rs in enumerate(gs):t['arity'+str(k+1)]+=len(rs)
    rows.append([d,i,code,a,z,gs,best[:2] if best else None,extra])
 print(json.dumps(dict(counts=t,ranges=sorted(rows,key=lambda r:(r[0],r[1],r[3]))),indent=2,sort_keys=True))
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
