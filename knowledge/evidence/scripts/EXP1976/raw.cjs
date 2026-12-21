const out=[];
for(const [h,q]of proof){
 const raw=fs.readFileSync(path.join(NET,h+'.sldprt'));assert(hash(raw)===h);
 const M=graph(raw,q),G=M.sourceParsed,N=new Map(G.nodes.map(n=>[n.index,n])),hidden=new Set(G.hidden??[]);
 const member=new Set(L.bodies(G).filter(x=>!hidden.has(x.ptr)).map(x=>x.ptr));
 const curves=G.nodes.filter(n=>n.name==='B_CURVE');
 const dimensions={}, owners={},primary=[];
 function count(a,b){a[b]=(a[b]??0)+1;}
 for(const c of curves){
  const k=N.get(c.values.nurbs);
  assert(k?.name==='NURBS_CURVE');
  count(dimensions,k.values.vertex_dim-(k.values.rational?1:0));
  count(owners,N.get(c.values.owner)?.name??'null or out-of-frame');
 }
 for(const e of G.nodes.filter(n=>n.name==='EDGE'&&member.has(n.values.owner))){
  let s=N.get(e.values.curve),wrap=[];
  while(s?.name==='TRIMMED_CURVE'&&!wrap.includes(s.index)){
   wrap.push(s.index);s=N.get(s.values.basis_curve);
  }
  if(['B_CURVE','SP_CURVE'].includes(s?.name)){
   const c=s.name==='B_CURVE'?s:N.get(s.values.b_curve);
   const b=N.get(c?.values.nurbs);
   assert(b?.name==='NURBS_CURVE');
   primary.push([e.index,e.values.owner,wrap,s.name,c.index,b.values.vertex_dim-(b.values.rational?1:0)]);
  }
 }
 out.push({h,code:q.code,config:q.sel.selected,curveDimensions:dimensions,declaredCurveOwners:owners,directSelectedSplineEdges:primary});
}
console.log(JSON.stringify(out));
