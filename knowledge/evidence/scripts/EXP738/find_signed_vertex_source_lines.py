from collections import Counter,defaultdict
import json,lzma,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,192)]
from arrays import arrays,inputs
from virtual import recover

def read(s):
 p=Path(s)
 return json.loads(lzma.open(p,'rt').read() if p.suffix=='.xz' else p.read_text())
sample=read(sys.argv[3])['rows']
W=defaultdict(list)
for r in sample:
 for v in r[15]:
  if v[6]==0xffffffff:
   assert r[14]==v[3]
   W[r[0]].append((r[5],r[14],v[5],r[16]))
placements={r[0][:8]:r for r in read(sys.argv[4])['rows']}
C=Counter();output=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8];code=f['version']
 if d not in W:continue
 ref=placements[d]
 i,start=ref[1],ref[4]
 stream=next(q for q in f['streams'] if q['id']==i)
 b=stream['data']
 A=list(arrays(b,code));B,_=recover(b,code,A);A.extend(x[0] for x in B)
 area=next(q for q in A if q[0]==start)
 pts,L=area[2:4]
 packed=[]
 _,_,origin,normal,matrix,_=ref[-1]
 def world(slot):
  x,y=struct.unpack_from('<2d',b,pts[slot][3]+2)
  return [v+matrix[3*j]*x+matrix[3*j+1]*y for j,v in enumerate(origin)]
 for q in L:
  p,n=struct.unpack_from('<2I',b,q[1])
  u,v=struct.unpack_from('<2H',b,q[3])
  if not all(a<len(pts) for a in (u,v)):continue
  packed.append([p,n,[world(u),world(v)]])
 for vertex,feature,order,loops in W[d]:
  way=[q for q in packed if q[0]==order]; eid=[q for q in packed if q[1]==order]
  plus=[q for q in packed if q[0]==order+1]
  C['rowsWithSignedSource']+=1;C['PLine']+=len(way)==1;C['secondaryIdLine']+=len(eid)==1
  output.append([d,i,code,stream['name'],vertex,feature,order,normal,way,eid,plus,loops])
print(json.dumps(dict(counts=C,rows=sorted(output)),indent=2,sort_keys=True))
