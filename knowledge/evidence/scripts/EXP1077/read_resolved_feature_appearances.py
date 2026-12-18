"""Check appearance payloads stored in feature archives against another archive."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

B = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(B/f'EXP{n}') for n in (183,191,317,327,329,1035)]
from arrays import inputs
from check_feature_appearance_copies import complete
from component_appearance import WIDE
from repeated_appearances import CLASS

FAMILIES={'CMgr','Config-N','DisplayLists','VisualStates','CnfgObjs'}
mark = re.compile(re.escape(WIDE))
R=[]
counts=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 h=f['sha']
 c=f['version']
 D=defaultdict(dict)
 streams=[s for s in f['streams'] if s['type'] in FAMILIES]
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':
   continue
  b=s['data']
  for m in mark.finditer(b):
   q=m.start()-12
   if q<0:
    continue
   try:r=complete(b,q,c,len(b))
   except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):continue
   if r is None:
    continue
   rgb,first,second,body,fields,ext,end,tail=r
   payload=b[q:end]
   k=sha256(payload).hexdigest()
   if k not in D:
    copies={}
    for peer in streams:
     t=peer['data'].find(payload)
     if t<0:
      continue
     e=complete(peer['data'],t,c,len(peer['data']))
     if e is None or e[-2]-t!=end-q:
      continue
     copies.setdefault(peer['type'],[]).append([peer['id'],t])
    D[k]=copies
   copies=D[k]
   counts['all']+=1
   if not copies:
    counts['noPeer']+=1
   else:
    counts['crossStream']+=1
   assert not b.startswith(CLASS,q-len(CLASS)) or q>=len(CLASS)
   tag=struct.unpack_from('<H',b,q-2)[0] if q>=2 else None
   shifted=[d for d in (-2,2) if q+d>=0 and complete(b,q+d,c,len(b))]
   R.append(dict(file=h,stream=s['id'],code=c,payload=q,end=end,firstEnd=first,secondEnd=second,
                 prefixEnd=body,bodyFields=fields,extended=ext,tail=tail,tag=tag,
                 declared=b[q-len(CLASS):q]==CLASS,rgbMatches=struct.unpack_from('<I',b,fields[3]+1)[0]==(rgb&0xffffff),
                 copies=copies,shifted=shifted,digest=k))
print(json.dumps(dict(counts=counts, rows=sorted(R,key=lambda r:(r['file'],r['stream'],r['payload']))),indent=1))
