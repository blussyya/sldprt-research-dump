"""Compare nonzero display copies with five neighboring named parameters."""
from bisect import bisect_left
from collections import Counter,defaultdict
from pathlib import Path
import json,math,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,195)]
from arrays import inputs
from parameters import features_tag,short
W=defaultdict(list);C=Counter();F=Counter();R=[]
for r in json.load(open(sys.argv[3]))['rows']:
 if r[13]:W[r[0],r[1]].append(r)
D=struct.Struct('<d')
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 if not any(k[0]==d for k in W):continue
 for s in f['streams']:
  i,b=s['id'],s['data']
  if (d,i) not in W:continue
  ns=list(short(b,features_tag(b),c));ix=[r[2] for r in ns]
  for d,i,c,p,a,z,owner,q,end,t,x,ss,tag,_,peer,seeds in W[d,i]:
   y=D.unpack_from(b,x+20)[0]
   assert math.isfinite(y) and y!=0
   k=bisect_left(ix,a)
   assert ns[k][2]==a
   cases=[]
   for shift in (-2,-1,0,1,2):
    at=k+shift
    if not 0<=at<len(ns):continue
    _,_,n,label=ns[at]
    n0=ns[at+1][0] if at+1<len(ns) else len(b)
    sh=[j for j in (0,4) if n+j+8<=n0 and D.unpack_from(b,n+j)[0]==y]
    nSame=label==ns[k][3]
    F[c,shift,nSame,'total']+=1
    F[c,shift,nSame,'equal']+=bool(sh)
    C[f'compared{shift}']+=1
    C[f'exact{shift}']+=bool(sh)
    if shift and nSame:
     C[f'comparedSameName{shift}']+=1
     C[f'exactSameName{shift}']+=bool(sh)
    if sh:cases.append([shift,n,nSame,sh])
   R.append([d,i,c,t,a,tag,cases])
print(json.dumps(dict(counts=C,byRelease=[[*k,n] for k,n in sorted(F.items())],rows=sorted(R)),indent=2,sort_keys=True))
