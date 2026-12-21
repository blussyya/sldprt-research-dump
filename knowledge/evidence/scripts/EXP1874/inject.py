from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s[s.index('function inspect('):]
a=s.index(' const r=residual.get(');b=s.index(' const N=',a)
s=s[:a]+''' const wanted=new Set(['REGION.owner','REGION.type','SHELL.edge','SHELL.vertex']);
 const r=g.spans.filter(x=>wanted.has(x.label)).map(x=>[x.start,x.end,x.label,x.kind]);
 const absent={};
 for(const n of g.nodes){
   const fields=n.type===19?['owner','type']:n.type===13?['edge','vertex']:[];
   for(const k of fields)if(!Object.hasOwn(n.values,k))bump(absent,n.name+'.'+k);
 }
'''+s[b:]
s=s.replace("refused.push([a,z,k,v,scope??null])","refused.push([a,z,k,v,scope??null,typeof v==='number'&&v?N.get(v)?.name??'unresolved':null,n.index])")
s=s.replace("return {accepted,refused,band};", """return {counts:{accepted:accepted.length,refused:refused.length},accepted,refused,band,absent,native:[nodes(12).length,nodes(19).length,nodes(13).length]};""")
print(s,end='')
