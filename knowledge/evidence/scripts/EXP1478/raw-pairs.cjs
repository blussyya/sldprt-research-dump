const result=[];
function shape(s,seen=new Set()){
 if(!s||seen.has(s))return null;seen.add(s);
 if(s.type==='offset')return ['offset',s.node,s.d,s.sense,shape(s.basis,seen)];
 if(s.type==='blendBound')return ['blendBound',s.node,s.boundary,shape(s.blend,seen)];
 if(s.type==='blend')return ['blend',s.node,s.blendType,s.range,s.senses,s.spine.type,s.surfaces.map(t=>shape(t,seen))];
 return [s.type,s.node,s.sense];
}
function compareNurbs(A,B,N,raw){
 function read(S){
  const nodes=raw.filter(n=>n.name==='B_SURFACE'&&n.values.node_id===S.node);
  assert.equal(nodes.length,1);
  const n=nodes[0],v=N.get(n.values.nurbs).values;
  const key=['bspline_vertices','u_knot_mult','v_knot_mult','u_knots','v_knots'];
  const meta=Object.fromEntries(Object.entries(v).filter(([k])=>!key.includes(k)));
  const data=Object.fromEntries(key.map(k=>[k,Object.values(N.get(v[k]).values)[0]]));
  return {meta,data,sense:n.values.sense};
 }
 const a=read(A),b=read(B), exact=(x,y)=>x.length===y.length&&x.every((v,i)=>Object.is(v,y[i]));
 return {sameSense:a.sense===b.sense,metadataDifferences:Object.keys(a.meta).filter(k=>!Object.is(a.meta[k],b.meta[k])),
         grid:[a.meta.n_u_vertices,a.meta.n_v_vertices,b.meta.n_u_vertices,b.meta.n_v_vertices],
         degrees:[a.meta.u_degree,a.meta.v_degree,b.meta.u_degree,b.meta.v_degree],rational:[a.meta.rational,b.meta.rational],
         arrays:Object.fromEntries(Object.keys(a.data).map(k=>{const x=a.data[k],y=b.data[k];
         return [k,{n:[x.length,y.length],exact:exact(x,y),reversed:exact(x,y.slice().reverse()),identicalPrefix:x.findIndex((q,i)=>!Object.is(q,y[i]))}];
        }))};
}
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h); if(!q||q.group!==group||!['316fc38a','82981f2a'].includes(h.slice(0,8)))continue;
 proof.delete(h);const M=graph(raw,q),records=[];
 const N=new Map(M.sourceParsed.nodes.map(x=>[x.index,x]));
 for(const e of M.edges.values()){
  let c=e.curve;while(c.type==='trimmed')c=c.basis; if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='blendBound/offset')continue;
  const r=c.surfaces.find(s=>s.type==='blendBound'), B=r.blend;
  const rawBound=M.sourceParsed.nodes.filter(x=>x.name==='BLEND_BOUND'&&x.values.node_id===r.node&&N.get(x.values.blend)?.values.node_id===B.node);
  const rawOwner=M.sourceParsed.nodes.filter(x=>x.name==='BLENDED_EDGE'&&x.values.node_id===B.node);
  const adj=M.faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.filter(k=>k.edge===e.id).map(k=>[f.id,f.surface.node,f.surface.type,k.sense])));
  const O=c.surfaces.find(x=>x.type==='offset'),other=B.surfaces[1-r.boundary];
  if(B.surfaces.includes(O))continue;
  assert(other.type==='offset'&&O.basis.type==='bspline'&&other.basis.type==='bspline');
  const trial=compareNurbs(O.basis,other.basis,N,M.sourceParsed.nodes);
  records.push({trial,edge:e.id,source:c.surfaces.map(s=>shape(s)),limits:[c.start?.type,c.end?.type],chart:c.chart.length,vertices:!!e.v,adj,
     rawBoundary:rawBound.map(x=>x.values.boundary),rawBackref:rawOwner.map(x=>x.values.boundary.map(p=>N.get(p)?.values.node_id??null))});
 }
 if(records.length)result.push({h,group,code:q.code,records});
}
console.log(JSON.stringify({parts:result.sort((a,b)=>a.h.localeCompare(b.h)),unmatched:proof.size}));
