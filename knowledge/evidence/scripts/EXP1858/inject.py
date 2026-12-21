from pathlib import Path
import sys
root=Path(sys.argv[1])
original=(root/'EXP1745/read.cjs').read_text()
net=(root/'EXP1744/read-net.cjs').read_text()
extract=original[original.index(' const bySpans='):original.index(' const curves=[];')]
tail=Path(__file__).with_name('scope.inc').read_text()+'''
 for (const c of C) for (const ref of c.surfaces) if(ref.kind==='B_SURFACE') {
   const s=P.get(ref.index);
   assert(s.type===124);
   shape(s);
 }
 return {shapes:[...shapes],scope};
'''
point=' return {C,data,counts};'
assert net.count(point)==1
net=net.replace(point,' return {C,data,counts,...sourceShapes(xt,g,C)};')
point='const rows=[],totals={};'
assert net.count(point)==1
net=net.replace(point,'function sourceShapes(b,g,C){\nconst P=new Map(g.nodes.map(n=>[n.index,n]));\n'+extract+tail+'}\n'+point)
net=net.replace('if(b.data.length) rows.push','rows.push').replace('C:b.C,data:b.data','C:b.C,data:b.data,shapes:b.shapes,scope:b.scope')
print(net,end='')
