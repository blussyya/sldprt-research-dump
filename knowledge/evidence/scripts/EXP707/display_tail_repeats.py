"""Check copied values and independently witnessed archive-local tags."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,json,math,struct,sys

P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,195,271,305)]
from arrays import inputs
from display_handle_repeats import short,u16
from display_favourite_spans import WORDS
from parameters import features_tag,short as params

C=Counter(); widths=Counter(); dist=Counter();W=defaultdict(list);K=defaultdict(set);S=defaultdict(list);out=[]
D=struct.Struct('<d')
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
for n in (336,358):
 for r in json.load(gzip.open(P/f'EXP{n}/ranges.json.gz','rt')):
  K[r[0][:8],r[1]].add(r[3] if n==358 else r[3]-10)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if not any(k[0]==d for k in W):continue
 for s in f['streams']:
  b,i=s['data'],s['id']
  if (d,i) not in W:continue
  T={u16(b,p) for p in K[d,i] if p>=0 and p+10<=len(b) and short(b,p) and b[p+2:p+10]==WORDS}
  try:N={v:label for p,q,v,label in params(b,features_tag(b),c)}
  except BAD:N={}
  current=[]
  for _,_,_,p,a,z,owner,B in W[d,i]:
   for first,e,H,t,x,need,copy,same,frames,old,words,tag in B:
    if not words or not tag:continue
    C['checkedTails']+=1
    hit=u16(b,t) in T
    C['withIndependentSameStreamTag']+=hit
    C['streamHasSeed']+=bool(T)
    vals=[D.unpack_from(b,x+j)[0] for j in (4,12,20,28,36,44,52,60)]
    pref=[D.unpack_from(b,a+j)[0] for j in (0,4)]
    C['copiedNonzero']+=bool(vals[2])
    C['zeroCopies']+=vals[2]==0
    C['copiedFinite']+=math.isfinite(vals[2])
    C['valueNonzeroSameParameter']+=bool(same)
    C['bothAccommodateNegative']+=vals[2]<0
    C['matrixBeforeCandidate']+=x+70<z
    for q in (0,1,3,5,6,7):
     C[f'field{q}Zero']+=vals[q]==0
     C[f'field{q}One']+=vals[q]==1
     C[f'field{q}MinusOne']+=vals[q]==-1
     C[f'field{q}EqualsCopy']+=vals[q]==vals[2]
    out.append([d,i,c,p,a,z,owner,first,e,t,x,need,int(hit),int(bool(vals[2])),same])
    current.append([a,owner,N.get(a),vals[2]])
  by=defaultdict(list)
  for r in current:
   by[r[1],r[2]].append(r)
  for k,L in by.items():
   if len(L)<2:continue
   vals={r[3] for r in L}
   C['sameNameRepeatedTails']+=1
   C['sameNameCopiedValueSame']+=len(vals)==1
   C['sameNameNonzeroCopiedValueSame']+=len(vals)==1 and next(iter(vals))!=0
   C['sameNameAllNonzero']+=all(vals)
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2,sort_keys=True))
