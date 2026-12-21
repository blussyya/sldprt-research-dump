from pathlib import Path
import sys
p,q=map(Path,sys.argv[1:])
s=p.read_text()
m='const records=[];'
assert s.count(m)==1
s=s.replace(m,q.read_text()+'\n'+m)
a=" const refusals={},comparison={}, witnesses={}, endpoints={exact:0,off:0},control={zeroDirection:0};"
b=a+"\n const cellCounts={},cellWitness={};const cellDigest=require('node:crypto').createHash('sha256');"
assert s.count(a)==1
s=s.replace(a,b)
a="   for(const [i,p] of pts.entries()){"
b="""   const cells=pts.map(p=>p.values.pvec.map(cell)),ob=c.values.pvec.map(cell),db=c.values.direction.map(cell);
   const masks=cells.map(p=>excludes(p,ob,db)),pair=excludes(cells[1],cells[0],db);
   cellDigest.update(JSON.stringify([a.index,vertices.map(r=>r.index),masks,pair])+'\\n');
   add(cellCounts,pair?'two endpoint equation excludes':'two endpoint equation overlaps');
   if(zero(cross(subtract(vec(pts[1].values.pvec),vec(pts[0].values.pvec)),d)))assert.equal(pair,0);
   if(pair&&!masks.some(Boolean)){add(cellCounts,'two endpoint exclusion despite both single overlaps');
      if(!cellWitness.pairOnly)cellWitness.pairOnly=[a.index,vertices.map(r=>r.index),masks,pair];}
   if(pair&&!cellWitness.pair)cellWitness.pair=[a.index,vertices.map(r=>r.index),masks,pair];
   for(const [i,p] of pts.entries()){"""
assert s.count(a)==1
s=s.replace(a,b)
a="      endpoints[numerator?'off':'exact']++;"
b=a+"""
      const mask=masks[i];
      add(cellCounts,p.values.owner===vertices[i].index?'referenced POINT back-link agrees':'referenced POINT back-link not checked as reciprocal');
      if(!numerator)assert.equal(mask,0);
      add(cellCounts,numerator?(mask?'literal mismatch excludes':'literal mismatch overlaps'):'literal exact control');
      if(mask&&!cellWitness.single)cellWitness.single=[a.index,vertices[i].index,mask];
"""
assert s.count(a)==1
s=s.replace(a,b)
a="const S={};"
b=a
a="states:S,refusals,endpoints,comparison,witnesses}"
b="states:S,refusals,endpoints,comparison,witnesses,cellCounts,cellWitness,cellDigest:cellDigest.digest('hex')}"
assert s.count(a)==1
s=s.replace(a,b)
print(s,end='')

