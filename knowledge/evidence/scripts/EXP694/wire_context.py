"""Bound the line reference by the adjacent indexed feature nodes."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys,math
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,268,302)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
W=defaultdict(list); C=Counter();L=Counter();seen=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if not W[d,i]:continue
  try:
   ns=[(a,k,names[k,n]) for a,z,k,n in candidates(b,features_tag(b)) if (k,n) in names]
  except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):ns=[]
  for r in W[d,i]:
   at,j=r[3:5]
   last=next((x for x in reversed(ns) if x[0]<at),None)
   after=next((x for x in ns if x[0]>at),None)
   C[c,j-at,last[2] if last else None]+=1
   seen.append([d,i,c,at,j,last,after])
print(json.dumps(dict(types=[[*k,n] for k,n in C.most_common()],rows=sorted(seen)),indent=2))
