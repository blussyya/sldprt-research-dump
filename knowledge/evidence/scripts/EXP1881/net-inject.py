from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s[:s.index('const res=')]+s[s.index('function inspect('):]
a=s.index(' const r=residual.get(');b=s.index(' const N=',a)
s=s[:a]+s[b:]
a=s.index(' const accepted=[],withheld=[];')
s=s[:a]+""" const pairs=new Set(['SP_CURVE:TRIMMED_CURVE','CONE:INTERSECTION','BLENDED_EDGE:INTERSECTION',
   'B_CURVE:SWEPT_SURF','BLENDED_EDGE:BLEND_BOUND','CONE:BLENDED_EDGE','CYLINDER:BLENDED_EDGE',
   'CYLINDER:INTERSECTION','INTERSECTION:BLENDED_EDGE']);
 const allowed=new Set();
 for(const n of g.nodes)if(n.type===141){
   const a=to(n,'shared_geometry'),b=to(n,'owner');
   if(pairs.has(a?.name+':'+b?.name))allowed.add(n.index);
 }
 const r=g.spans.filter(s=>allowed.has(s.node)&&targetFields.has(s.label)).map(s=>[s.start,s.end,s.label,s.kind]);
"""+s[a:]
s=s.replace("return {accepted,withheld,rings:[...rings.values()]};", """return {counts:{accepted:accepted.length,withheld:withheld.length},accepted,withheld,rings:[...rings.values()]};""")
print(s,end='')
