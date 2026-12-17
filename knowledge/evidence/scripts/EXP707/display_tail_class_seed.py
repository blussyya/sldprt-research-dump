"""Check earlier literal display declarations as independent tag witnesses."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,271,305,336)]
from arrays import inputs
from display_handle_repeats import WIDTH,FIXED,bounds,short,strings,u16
from display_favourite_spans import WORDS
from post_favourite_settings import IDENTITY,WIDE_EMPTY,literal_class

C=Counter(); W=defaultdict(list); R=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
DECL=re.compile(rb'\xff\xff\x01\x00[\x05-\x5f]\x00moDisplay[A-Za-z]{1,50}Dim_c')
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)

def exits(b,stop,code):
 n=[198,202,206,210,306,310]+([326] if code>=9000 else [])+([370] if code>=11000 else [])
 for gap in (282,310):
  t=stop+gap
  v=t+10
  if v+n[-1]+4<=len(b) and short(b,t) and b[t+2:v]==WORDS and b[v+70:v+142]==IDENTITY:
   if all(b[v+k:v+k+4]==WIDE_EMPTY for k in n):yield t

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if c not in FIXED or not any(k[0]==d for k in W):continue
 for s in f['streams']:
  b,i=s['data'],s['id']
  if not W.get((d,i)):continue
  known=defaultdict(list)
  for decl in DECL.finditer(b):
   if decl.end()-decl.start()-6!=u16(b,decl.start()+4):continue
   h0=bounds(b,decl.end(),c)
   if h0 is None:continue
   h,n=h0
   raw=u16(b,h)
   if raw==0xffff:
    if b[h+2:h+4]!=b'\x01\0':continue
    q=u16(b,h+4)
    if not 4<=q<=76 or not re.fullmatch(rb'mo[A-Za-z0-9_]+',b[h+6:h+6+q]):continue
    e=h+6+q
   elif short(b,h):e=h+2
   else:continue
   for width in {WIDTH[c],WIDTH[c]-4,WIDTH[c]+4,WIDTH[c]+8,WIDTH[c]+10}:
    if (tail:=strings(b,e+width)) is None:continue
    for t in exits(b,tail[-1],c):
     if not literal_class(b,h,t):known[u16(b,t)].append((decl.start(),t,width))
     elif raw==0xffff:known[u16(b,t)].append((decl.start(),t,width))
  for d,i,c,p,a,z,owner,F in W[d,i]:
   for first,e,H,t,x,need,copy,same,frames,old,words,tag in F:
    if not words or not tag:continue
    seeds=known.get(u16(b,t),[])
    C['candidates']+=1
    C['hasLiteralSeedInStream']+=bool(known)
    C['exactTagFromLiteralSeed']+=bool(seeds)
    C['independentEarlierLiteralSeed']+=any(u<a and q!=t for u,q,w in seeds)
    if seeds:R.append([d,i,c,t,a,seeds[:8]])
print(json.dumps(dict(counts=C,rows=sorted(R)),indent=2,sort_keys=True))
