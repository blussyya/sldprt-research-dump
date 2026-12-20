"""Keep the checked native EDGE/FIN scope and add literal periodic supports."""
from pathlib import Path
import sys

p=Path(sys.argv[1]).read_text()
old="""      if(['PLANE','CYLINDER'].includes(s.name)){const x=s.values;geo={p:x.pvec,a:x.normal??x.axis,x:x.x_axis,r:x.radius??null};}"""
new="""      if(['SPHERE','TORUS'].includes(s.name)){const x=s.values;geo={p:x.centre??x.pvec,a:x.axis,x:x.x_axis,r:x.radius??null,M:x.major_radius??null,m:x.minor_radius??null};}"""
assert p.count(old)==1
p=p.replace(old,new)
old="    if(invalid){end({status:'raw LOOP or face owner failure'});continue;}"
new=old+"\n    if(!fs.some(x=>x.signature))continue;"
assert p.count(old)==1
print(p.replace(old,new).replace('RRR.sort((a,b)=>','RRR.filter(x=>x.fs?.some(s=>s.signature)).sort((a,b)=>'))
