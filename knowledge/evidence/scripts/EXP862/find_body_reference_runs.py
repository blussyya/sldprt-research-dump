"""EXP-862. Find the compact body-reference records in complete ResolvedFeatures streams."""
from pathlib import Path
import re,struct,sys,json,collections
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{k}') for k in (183,203,226)]
from arrays import inputs
from feature_nodes import candidates,features_tag
base=re.compile(rb'(?:\x00|\x80)\xff{16}')
counts=collections.Counter()
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 counts['files']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data']; counts['streams']+=1
  rows=[]
  for z in base.finditer(b):
   a=z.start()-46
   if a<4 or a+148>len(b):continue
   T1,T2=struct.unpack_from('<2H',b,a)
   if not (0x8000<=T1<0xffff and 0x8000<=T2<0xffff):continue
   X=struct.unpack_from('<I',b,a+11)[0]
   if not 0<X<10000 or struct.unpack_from('<I',b,a+15)[0]!=X:continue
   if b[a+4:a+11]!=bytes.fromhex('02000000000000'):continue
   if b[a+19:a+47]!=bytes(28) or b[a+63:a+84]!=bytes(21) or b[a+88:a+148]!=bytes(60):continue
   key=struct.unpack_from('<I',b,a+84)[0]
   rows.append([a,T1,T2,X,key])
  if not rows:continue
  counts['rows']+=len(rows)
  try:F=list(candidates(b,features_tag(b)))
  except (AssertionError,struct.error,UnicodeError):F=[]
  cluster=[]
  for r in rows:
   if not cluster or r[0]-cluster[-1][-1][0]!=148:cluster.append([])
   cluster[-1].append(r)
  groups=[]
  for c in cluster:
   a=c[0][0];expected=struct.unpack_from('<H',b,a-2)[0];plus=[f for f in F if f[0]<a][-1:]
   groups.append([a,len(c),expected,plus,c])
  out.append([f['sha'],f['version'],s['id'],groups])
  counts['groups']+=len(groups)
print(json.dumps(dict(counts=counts,lists=out)))
