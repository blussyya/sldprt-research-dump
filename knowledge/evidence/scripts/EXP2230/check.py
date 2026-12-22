from fractions import Fraction as F
from collections import Counter
import json,struct,sys
S=sys.argv[1]
from pathlib import Path
p=Path(S)/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'))
def decode(w):return [F(struct.unpack('>d',bytes.fromhex(k))[0])for k in w]
def incidence(x,r):
 if not r:return None
 kind=r['type']; W=[decode(w)for w in r['words']]
 if kind=='LINE':
    o,d=W
    return not sq(cross(sub(x,o),d)) if sq(d) else None
 if kind=='PLANE':
    o,n=W
    return not dot(sub(x,o),n) if sq(n) else None
 if kind in ('CIRCLE','CYLINDER'):
    o,n,u,R=W
    if not ortho(n,u) or R[0]<=0:return None
    d=sub(x,o)
    return sq(d)==R[0]**2 and not dot(d,n) if kind=='CIRCLE' else sq(cross(d,n))==R[0]**2
for line in sys.stdin:
 d=json.loads(line);rows=d.pop('rows',[]); C=Counter()
 for r in rows:
  c=r['curve'];C['curve:'+str(c['type'] if c else 'absent')]+=1
  if not r['guard']:C['endpointGuardRefused']+=1;continue
  C['endpointGuardPassed']+=1
  for w in r['points']:
   x=decode(w)
   for t in [c,*r['supports']]:
    q=incidence(x,t)
    C[(t['type'] if t else 'absent')+('Unsupported' if q is None else 'Exact' if q else 'Miss')]+=1
 print(json.dumps(d|{'counts':C},sort_keys=True,separators=(',',':')))
