{
const out=[];
const word=x=>{const b=Buffer.alloc(8);b.writeDoubleBE(x);return b.toString('hex');};
const Q=x=>Array.from(x??[],word);
function capture(n,N){
 if(!n)return null;
 const v=n.values;
 if(n.name==='TRIMMED_CURVE'){
  const base=N.get(v.basis_curve);
  if(base?.name==='TRIMMED_CURVE')return {kind:'nested wrapper',id:n.values.node_id};
  return {kind:n.name,id:n.values.node_id,sense:v.sense,t:[word(v.parm_1),word(v.parm_2)],
      points:[Q(v.point_1),Q(v.point_2)],basis:capture(base,N)};
 }
 if(n.name==='LINE')return {kind:n.name,id:v.node_id,sense:v.sense,p:Q(v.pvec),d:Q(v.direction)};
 if(n.name==='CIRCLE'||n.name==='ELLIPSE')return {kind:n.name,id:v.node_id,sense:v.sense,p:Q(v.centre),
     a:Q(v.normal),x:Q(v.x_axis),radius:[v.radius??v.major_radius,v.radius??v.minor_radius].map(x=>x==null?null:word(x))};
 if(n.name!=='B_CURVE')return {kind:n.name,id:v.node_id};
 const b=N.get(v.nurbs)?.values;
 if(!b)return {kind:'unread basis',id:v.node_id};
 return {kind:n.name,id:v.node_id,sense:v.sense,d:b.degree,n:b.n_vertices,dims:b.vertex_dim,rat:b.rational,
     periodic:b.periodic,closed:b.closed,knots:Q(N.get(b.knots)?.values.knots),mult:N.get(b.knot_mult)?.values.mult??[],
     ctrl:Q(N.get(b.bspline_vertices)?.values.vertices)};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group)continue;proof.delete(h);
 const M=graph(raw,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),seen=new Map(),hidden=new Set(p.hidden??[]);
 for(const f of p.nodes.filter(x=>x.name==='FACE')){
    const t=N.get(f.values.surface),o=N.get(f.values.shell)?.values.body||N.get(f.values.front_shell)?.values.body;
    if(t?.name!=='SPUN_SURF'||hidden.has(o))continue;
    const x=t.values;
    if(!seen.has(t.index)){
      const v=capture(N.get(x.profile),N);
      const w=y=>typeof y==='number'?word(y):null;
      seen.set(t.index,{h,group,code:q.code,config:q.sel.selected,rawSurface:t.index,faceIndices:[],profile:v,axis:Q(x.axis),centre:Q(x.base),
                x:Q(x.x_axis),start:Q(x.start),end:Q(x.end),params:[w(x.start_param),w(x.end_param)],scale:w(x.scale)});
    }
    seen.get(t.index).faceIndices.push(f.index);
 }
 out.push(...seen.values());
}
assert.equal(proof.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.rawSurface-b.rawSurface)));
}
