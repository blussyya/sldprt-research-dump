from collections import Counter,defaultdict
import json,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,203)]
from arrays import inputs
from feature_nodes import xml,features_tag,candidates

traces=json.loads(Path(sys.argv[3]).read_text())['edgeEnds']
tail={r[1]:r for r in traces if r[0]=='iceBodyClosed'}
C=Counter()
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8]
 if d not in tail:continue
 _,_,c,start,end,ice,_,spec,from_kind,next_index=tail[d]
 index=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 ns={(int(n.get('id')),n.get('Name')):n.tag for n in xml(index) if n.get('id') and n.get('Name')}
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data']
  try: found=[(a,p,q,ns[p,q]) for a,_,p,q in candidates(b,features_tag(b)) if (p,q) in ns]
  except (AssertionError,KeyError,IndexError,ValueError,struct.error,UnicodeError):continue
  next2=[(a,p,k) for a,p,q,k in found if a>end-4][:3]
  if not next2:continue
  offset=next2[0][0]-end
  C[c,spec,from_kind,offset]+=1
  out.append([d,c,start,end,ice,spec,from_kind,next_index,next2])
print(json.dumps({'counts':[[*k,n] for k,n in sorted(C.items(),key=str)],'rows':sorted(out)},indent=2))
