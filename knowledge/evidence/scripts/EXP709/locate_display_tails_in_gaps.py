"""Find display tails without an adjacent parameter-name pair."""
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import gzip,lzma,json,re,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,305,336)]
from arrays import inputs
from display_favourite_spans import WORDS
from post_favourite_settings import IDENTITY,WIDE_EMPTY
from display_handle_repeats import strings,short,u16

W=defaultdict(list); F=defaultdict(set); E=defaultdict(set); C=Counter(); by=Counter(); R=[]
gate=sys.argv[3]
if gate!='-':
 for r in json.load(open(gate))['rows']:
  if r[5]-r[4]>375:W[r[0],r[1]].append(r)
path=Path(sys.argv[4])
stream=lzma.open(path,'rt') if path.suffix=='.xz' else path.open()
with stream as source:
 for d,i,c,p,a,z,own,q,end,t,x,empty,tag,copied,same,seeds in json.load(source)['rows']:
  F[d,i].add(t)
  if tag:E[d,i].add(t)
for n in (336,358):
 for r in json.load(gzip.open(P/f'EXP{n}/ranges.json.gz','rt')):
  E[r[0][:8],r[1]].add(r[3] if n==358 else r[3]-10)
L=re.compile(rb'\xff\xfe\xff')
I=re.compile(re.escape(IDENTITY))
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if c<7000 or gate!='-' and not any(k[0]==d for k in W):continue
 for s in f['streams']:
  b,i=s['data'],s['id']; rows=W.get((d,i))
  if gate=='-' and s['type']=='Config-N-ResolvedFeatures':rows=[(d,i,c,s['type'],0,len(b),None,None)]
  if not rows:continue
  known={u16(b,t) for t in E[d,i] if 0<=t<=len(b)-10 and short(b,t) and b[t+2:t+10]==WORDS}
  markers=[m.start() for m in L.finditer(b)]
  by_start=sorted(rows,key=lambda r:r[4]); starts=[r[4] for r in by_start]
  for m in I.finditer(b):
   x=m.start()-70;t=x-10
   if t<0 or not short(b,t) or b[t+2:x]!=WORDS:continue
   j=bisect_right(starts,t)-1
   if j<0:continue
   r=by_start[j];a,z=r[4:6]
   offsets=[198,202,206,210,306,310]+([326] if c>=9000 else [])+([370] if c>=11000 else [])
   if x+offsets[-1]+4>z:continue
   if any(b[x+k:x+k+4]!=WIDE_EMPTY for k in offsets):continue
   if b[x+20:x+28]!=b[x+36:x+44]:continue
   C['tailInsideUnassignedInterval']+=1
   C['alreadyClaimedWithinNamedParameters']+=t in F[d,i]
   for sep in (282,310):
    end=t-sep
    ll=bisect_right(markers,max(a-1,end-2048))
    rr=bisect_left(markers,end-3)
    for q in markers[ll:rr]:
     s0=strings(b,q)
     if s0 is None or s0[-1]!=end:continue
     C['exactStringBridge']+=1
     C['independentSameStreamTag']+=u16(b,t) in known
     by[r[6],r[7],u16(b,t) in known,t in F[d,i]]+=1
     R.append([d,i,c,a,z,r[6],r[7],q,end,t,x,offsets,int(u16(b,t) in known),int(t in F[d,i])])
print(json.dumps(dict(counts=C,groups=[[*k,n] for k,n in by.most_common(70)],rows=sorted(R)),indent=2,sort_keys=True))
