"""Read the two-support variant and the following body record, if present."""
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203,226)]
from arrays import inputs

J=json.load(sys.stdin)
T={(d,i):g for d,c,i,g in J['rows'] if any(q[5]==2 for q in g)}
rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 for s in f['streams']:
  k=f['sha'],s['id']
  if k not in T:continue
  b=s['data']
  for a,z,t,n,g,K,o,A,F in T[k]:
   if K!=2:continue
   assert b[a+94]==4 and a+124==F[0][0]
   safe=[a]
   for j in range(a+148,z-147):
    if (b[j+2:j+11]==b[a+2:a+11] and b[j+11:j+19]==b[a+11:a+19]
        and b[j+19:j+84]==b[a+19:a+84]):
     safe.append(j)
   assert len(safe)==n
   R=[]
   for j,end in zip(safe,safe[1:]+[z]):
    forms=[q for q in F if j+124<=q[0] and q[0]+20<=end]
    tag,=struct.unpack_from('<H',b,j+84)
    if len(forms)==4:
     assert tag>=0x8000 and b[j+84:j+102]==b[a+84:a+102] and b[j+106:j+122]==b[a+106:a+122]
     R.append(dict(offset=j,length=end-j,form=tag,names=forms))
    else:
     assert not forms and tag<0x8000 and end-j==148
     R.append(dict(offset=j,length=148,localWord=tag))
   assert sum(len(e.get('names',[])) for e in R)==len(F)
   rows.append(dict(file=k[0],version=f['version'],stream=k[1],start=a,end=z,owner=o[2],atom=A,records=R))
print(json.dumps(rows))
