from collections import Counter
import json
import lzma
import sys
from pathlib import Path

def read(path):
 file=Path(path)
 return json.loads(lzma.open(file,'rt').read() if file.suffix=='.xz' else file.read_text())
profiles={(r[0],r[1]):r[12][0] for r in read(sys.argv[1])['vertices'] if r[12][1][2]==33}
depth={}
for r in read(sys.argv[2])['allocations']:
 if r[-1]:depth.setdefault((r[0],r[1]),r[-2])
streams={(r[0][:8],r[1],r[6]-2):r[3] for r in read(sys.argv[4])['rows']}
sample=read(sys.argv[3])['rows']
out=[];counts=Counter()
for row in sample:
 d,i,c,_,_,at,*_=row
 names=row[15];loops=row[16]
 profile=profiles[d,c]
 sk=profile[10]
 assert sk['planeFeature']==3
 M=sk['rotation']; o=sk.get('offset') or [0,0,0]
 def world(k):
  _,x,y=sk['points'][k]
  return [v+M[i][0]*x+M[i][1]*y for i,v in enumerate(o)]
 data=[]
 for u in names:
  if u[6]==0xffffffff:
   data.append(None)
  else:
   assert u[3]==33
   p=u[5]
   if u[2]=='@shortChooserFirst':
    assert p in (0,1)
    data.append(['cap',p,o[1]+depth[d,c]*p])
    counts['cap']+=1
   else:
    assert u[2]=='@shortChooserNext'
    lines=[(n,k,[world(a),world(b)]) for k,a,b,n in sk['lines'] if k>0 and n in sk['chain'][0]]
    sP=[t for t in lines if t[0]==p];id=[t for t in lines if t[1]==p];plus=[t for t in lines if t[0]==p+1]
    data.append(['side',p,sP,id,plus])
    counts['side']+=1
 out.append([d,i,c,streams[d,i,at],at,data,loops])
print(json.dumps(dict(counts=counts,rows=out),indent=2,sort_keys=True))
