"""EXP-638. Locate the embedded sketch face before a checked plane reference."""
import json,re,struct,sys
from pathlib import Path
from bisect import bisect_right
from collections import Counter, defaultdict
P=Path(__file__).resolve().parents[1];sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,226,302,633)]
from feature_nodes import inputs,candidates,features_tag,xml
from component_face_spans import WRAPPER,width
from face_poses import FACE,pose
W=defaultdict(list)
for d,i,c,p,a,*_ in json.loads(Path(sys.argv[3]).read_text())['results']:W[d,i].append((p,a))
O=[]; C=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version'];ss={s['type']:s for s in f['streams']};kw=ss.get('KeyWords') or ss.get('KeyWords__ZLB')
 if not any(v==d[:8] for v,i in W) or not kw:continue
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  b,i=s['data'],s['id']
  groups=W.get((d[:8],i))
  if not groups:continue
  ns=[(p,q,k,names[k,n]) for p,q,k,n in candidates(b,features_tag(b)) if (k,n) in names]
  oo=[t[0] for t in ns]
  planes={}
  for m in re.finditer(re.escape(FACE),b):
   off=m.end()
   try:o,n,_,R,tail,v,z=pose(b,off)
   except (AssertionError,IndexError,struct.error):continue
   for gap in (23,31):
    a=z+gap
    if b.startswith(WRAPPER,a):planes[a+len(WRAPPER)+width(c)+5]=[o,n,R,v,struct.unpack_from('<4d',b,z-32),m.start(),z-32]
  for a,p in groups:
   o,n,R,v,box,loc,boxAt=planes[p]
   j=bisect_right(oo,loc)-1; left=oo[j]; right=oo[j+1] if j+1<len(oo) else len(b)
   packs=[r for r in s['parts'] if left<=r['start']<r['end']<=loc]
   C['partBeforePlane']+=bool(packs)
   C['geometricPartBeforePlane']+=any(r['kind']=='partition' for r in packs)
   C['bracketRole.'+ns[j][-1]]+=1
   O.append([d,i,c,a,p,loc,left,right,s['name'],o,n,R,v,box,packs,boxAt])
print(C)
Path(sys.argv[4]).write_text(json.dumps(O))
