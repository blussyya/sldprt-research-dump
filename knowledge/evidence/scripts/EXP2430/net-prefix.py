import sys,re,json
from collections import Counter
from pathlib import Path
from base64 import b64decode
S=Path(sys.argv[1]);sys.path[:0]=[str(S/f'EXP{x}') for x in (567,268,266)]
from standalone_topology_prefixes import prefix
from short_reference_prefixes import KEY
C=Counter();by=Counter();out=[]
for line in sys.stdin:
 q=json.loads(line);C['streams']+=1
 for i,raw in enumerate(q['blocks']):
  b=b64decode(raw,validate=True); C['blocks']+=1
  for m in re.finditer(re.escape(KEY),b):
   at=m.start()-20
   p=prefix(b,at)
   if not p:continue
   C['prefix']+=1
   C['displacedPrefix']+=sum(bool(prefix(b,at+d)) for d in (-4,-2,2,4))
   c=int.from_bytes(b[:4],'little')
   by[c]+=1
   affected=b[at+38:at+62]
   if affected.startswith(bytes.fromhex('ffff0100')):
    n=int.from_bytes(affected[4:6],'little')
    name=affected[6:6+n]
    C['followedByEndFaceLiteral']+=name==b'moEndFaceSurfIdRep_c'
   out.append(dict(h=q['h'],i=q['i'],j=i,at=at-2,c=c,digest=q['stream'],variant=p[2],
                   followingEndFaceLiteral=affected.startswith(bytes.fromhex('ffff01001400')+b'moEndFaceSurfIdRep_c')))
print(json.dumps(dict(counts=C,byCode=by,rows=out),sort_keys=True,separators=(',',':')))
