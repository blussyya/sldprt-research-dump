"""Test literal free-axis boundary controls against incident raw planes."""
from fractions import Fraction as F
import json,sys
out=[]
ids={4349,4353,4369,4381,6264,8204,8236}
for line in open(sys.argv[1]):
 q=json.loads(line)
 if q['edge'] not in ids:continue
 k=q['raw']; n=k['nv'];d=k['dim']
 assert d==3 and not k['rat'];p=k['degree'][1]
 vv=[F(v)for v,m in zip(k['knots'][1],k['mult'][1])for _ in range(m)]
 assert vv.count(vv[p])==vv.count(vv[n])==p+1 and vv[p]<vv[n]
 bands=[]
 for uv,P,L in zip(q['seeds'],q['vertices'],q['capCandidates']):
  i=0 if abs(F(uv[1])-vv[p])<=abs(F(uv[1])-vv[n]) else n-1
  controls=[[F(x)for x in k['H'][(j*n+i)*3:(j*n+i+1)*3]]for j in range(k['nu'])]
  p0=list(map(F,P));tests=[]
  for M in L:
   N=list(map(F,M['n']));O=list(map(F,M['p']));assert sum(x*x for x in N)
   f=lambda X:sum((v-w)*a for v,w,a in zip(X,O,N))
   tests.append(dict(face=M['face'],plane=M['plane'],exactWholeBoundary=all(f(x)==0 for x in controls),exactArchivedVertex=f(p0)==0))
  bands.append(dict(bound='min'if i==0 else'max',candidates=tests))
 out.append(dict(edge=q['edge'],bounds=bands))
assert len(out)==7
print(json.dumps(out,separators=(',',':')))
