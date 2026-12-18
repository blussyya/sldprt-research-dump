"""Compare the two numeric axes in independently framed display tails."""
from collections import Counter,defaultdict
from pathlib import Path
import json,lzma,math,struct,sys
P=Path(__file__).resolve().parents[1]
original_root,original_maps,older_root,older_maps,older_witness=map(Path,sys.argv[1:])
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs
W=defaultdict(set)
orig=json.loads(lzma.decompress((P/'EXP735'/'original-vector-offsets.json.xz').read_bytes()))
old=json.loads(lzma.decompress(older_witness.read_bytes()))
for d,i,c,a,a24,z,*_ in orig['rows']:
 W[d,i].add((c,a,z,'original'))
for d,i,c,a,z in old:
 W[d,i].add((c,a,z,'earlier'))
T=1e-12
C=defaultdict(Counter);by=defaultdict(Counter);R=[];seen=set()
for root,mp in [(original_root,original_maps),(older_root,older_maps)]:
 for f in inputs(Path(root),Path(mp)):
  h=f['sha']
  assert h not in seen
  seen.add(h)
  d=h[:8]
  for st in f['streams']:
   b=st['data']
   for c,a,z,cohort in sorted(W.pop((d,st['id']),())):
    n=z-a;assert n in (282,310) and c==f['version']
    def v(o):return struct.unpack_from('<3d',b,a+o)
    def unit(u):return all(math.isfinite(x)for x in u)and abs(math.hypot(*u)-1)<=T
    def d0(x,y):return max(abs(s-t)for s,t in zip(x,y))
    def dot(x,y):return sum(s*t for s,t in zip(x,y))
    k=C[cohort];l=by[(cohort,c,n)]
    v1=v(0);ok=unit(v1)
    k['total'+str(n)]+=1
    k['firstUnit'+str(n)]+=ok
    assert ok
    l['eligible']+=1;k['firstZzero'+str(n)]+=abs(v1[2])<=T
    if n==282:
     k['shortUnitAt194']+=unit(v(194))
     k['shortNegativeSentinelAt48']+=struct.unpack_from('<d',b,a+48)[0]==-1
     for off in (32,40,48):
      k['shortUnit'+str(off)]+=unit(v(off))
      if unit(v(off)):k['shortUnitUsesSentinel'+str(off)]+=v(off)[(48-off)//8]==-1
     R.append([h,c,st['id'],a,z,cohort,'short'])
     continue
    u=v(194)
    rot=(-v1[1],v1[0],0.)
    status='nonUnit'
    if u==(0.,0.,0.):
     status='zero'
    elif unit(u):
     same=d0(u,v1)<=T
     opposite=d0(u,tuple(-x for x in v1))<=T
     projection=dot(v1,u)
     if same:status='same'
     elif opposite:status='opposite'
     elif abs(projection)<=T:
      status='perpendicular'
      if d0(u,rot)<=T:l['plusXYQuarterTurn']+=1
      elif d0(u,tuple(-x for x in rot))<=T:l['minusXYQuarterTurn']+=1
      elif abs(abs(u[2])-1)<=T:l['axisZ']+=1
      else:l['otherPerpendicular']+=1
     else:status='unrelatedUnit'
    for shift in (-8,-4,-2,2,4,8):
     w=v(194+shift)
     if unit(w):
      k['unitShift'+str(shift)]+=1
      if abs(dot(w,v1))<=T or d0(w,v1)<=T:k['relatedShift'+str(shift)]+=1
    k[status]+=1;l[status]+=1
    P=[v(off)for off in (56,80,104,128)]
    U=list(dict.fromkeys(P))
    assert all(math.isfinite(t)for p in P for t in p)
    measured=None
    if P[0]==P[1] and P[2]==P[3] and math.dist(P[0],P[2])>1e-12:
      if struct.unpack_from('<d',b,a+40)[0]!=0:
       k['pairedPointsNonzeroEarly']+=1
      elif unit(u):
       D=tuple(q-p for p,q in zip(*U))
       pr=abs(dot(u,D)); wrong=abs(dot(v1,D)); chord=math.hypot(*D)
       stored=struct.unpack_from('<d',b,a+274)[0]
       other=struct.unpack_from('<d',b,a+298)[0]
       k['pairedProjectionTest']+=1
       k['secondProjectionExact']+=abs(stored-pr)<=1e-9
       k['firstProjectionExact']+=abs(stored-wrong)<=1e-9
       k['secondBeatsFirst']+=abs(stored-pr)<=1e-9<abs(stored-wrong)
       k['firstBeatsSecond']+=abs(stored-wrong)<=1e-9<abs(stored-pr)
       k['projectionShorterThanChord']+=pr<chord-1e-9
       k['otherCopiesProjection']+=abs(other-pr)<=1e-9
       k['shiftedLengthExact']+=abs(stored-pr-1e-6)<=1e-9
       measured=[abs(stored-pr)<=1e-9,abs(stored-wrong)<=1e-9,pr<chord-1e-9,abs(other-pr)<=1e-9]

    R.append([h,c,st['id'],a,z,cohort,status,measured])
assert not W
print(json.dumps(dict(counters=C,by=[[*k,v]for k,v in sorted(by.items())],remaining=len(W),rows=sorted(R)),indent=1))
