const names=new Map(fs.readdirSync(NET).filter(n=>n.endsWith('.sldprt')).map(n=>[n.slice(0,-7),n]));
for(const [h,q] of proof){
 const raw=fs.readFileSync(path.join(NET,names.get(h)));
 assert(hash(raw)===h);
 const M=graph(raw,q),P=M.sourceParsed, F=M.faces.reduce((o,f)=>(o[f.surface.type]=(o[f.surface.type]??0)+1,o),{});
 const E=[...M.edges.values()].reduce((o,e)=>(o[e.curve.type]=(o[e.curve.type]??0)+1,o),{});
 console.log(JSON.stringify([h,q.code,q.sel.selected,F,E,M.vertices.size,P.nodes.filter(n=>n.name==='BODY').length]));
}
