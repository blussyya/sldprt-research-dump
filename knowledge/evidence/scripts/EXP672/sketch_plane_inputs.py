from bisect import bisect_left, bisect_right
from collections import Counter
import json,re,struct,sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,226,302)]
from feature_nodes import inputs,candidates,features_tag,xml
from face_poses import FACE,pose

counts=Counter()
rows=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if not kw:continue
 names={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data'];ix=s['id']
  try:ns=[(p,k,names[k,n]) for p,q,k,n in candidates(b,features_tag(b)) if (k,n) in names]
  except (AssertionError,IndexError,struct.error,UnicodeError):continue
  ns.sort()
  if not ns:continue
  starts=[t[0] for t in ns]
  pres=sorted((x for x in s['parts'] if x['kind'] in ('partition','plain') and x['mode']=='frame'),key=lambda x:x['start'])
  ps=[x['start'] for x in pres]
  if not ps:continue
  prev=-1
  for m in re.finditer(re.escape(FACE),b):
   try:o,n,_,R,a,v,z=pose(b,m.end())
   except (AssertionError,IndexError,struct.error):continue
   loc=m.start()
   j=bisect_right(starts,loc)-1;k=bisect_left(ps,loc)-1
   if j<0 or k<0 or pres[k]['end']>loc:continue
   at,sketch,role=ns[j]
   counts['nearestIndexedRole.'+role]+=1
   if role not in ('ProfileFeature','3DProfileFeature','Sketch') or pres[k]['start']<max(at,prev):continue
   boxAt=z-32
   rows.append([d,ix,c,loc,sketch,loc,at,ns[j+1][0] if j+1<len(ns) else len(b),s['name'],
        o,n,R,v,struct.unpack_from('<4d',b,boxAt),[pres[k]],boxAt])
   prev=z
   counts['candidates']+=1
Path(sys.argv[3]).write_text(json.dumps(rows,separators=(',',':'))+'\n')
print(dict(counts))
