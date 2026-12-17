"""Check the archive tag immediately after the second cached plane."""
from collections import defaultdict,Counter
from pathlib import Path
import json,re,struct,sys
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs
W=defaultdict(list);C=Counter(); out=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for st in f['streams']:
  i,b=st['id'],st['data']
  for r in W[d,i]:
   at=r[3];end=r[10][3];stop=r[4]
   for role,cSpan in [('first',r[8]),('second',r[10])]:
    t=cSpan[2]
    C[role+'TailTripleAllZero']+=b[t+33:t+57]==bytes(24)
   tag=struct.unpack_from('<H',b,end)[0] if stop>=end+2 else 0
   if stop==end+2 and 0x8000<=tag<0xffff:
    C['immediateShortTag']+=1;out.append([d,i,c,at,end,stop,'short']);continue
   if tag==65535 and end+6<=stop:
    schema,n=struct.unpack_from('<HH',b,end+2)
    v=b[end+6:stop]
    if n==len(v) and schema==1 and re.fullmatch(rb'[A-Za-z][A-Za-z0-9_]*',v):
     C['immediateLiteral']+=1;out.append([d,i,c,at,end,stop,'literal',v.decode()]);continue
   C['otherTrailer']+=1
   out.append([d,i,c,at,end,stop,'unassigned'])
print(json.dumps(dict(counts=C,rows=sorted(out)),indent=2))
