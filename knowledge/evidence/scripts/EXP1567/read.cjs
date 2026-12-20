const pscope=[];
function bits(x){
 if(Array.isArray(x))return x.map(bits);
 if(x==null)return null;
 const b=Buffer.alloc(8);b.writeDoubleLE(x);return b.toString('hex');
}
function ownLoop(N,a){
 const l=N.get(a?.values.loop);
 if(l?.name!=='LOOP')return null;
 const seen=new Set();let ptr=l.values.fin;
 while(ptr&&!seen.has(ptr)){
    seen.add(ptr);const f=N.get(ptr),b=N.get(f?.values.backward),u=N.get(f?.values.forward);
    if(f?.name!=='FIN'||f.values.loop!==l.index||b?.values.forward!==ptr||u?.values.backward!==ptr)return null;
    ptr=f.values.forward;
 }
 return ptr===l.values.fin&&seen.has(a.index)?l:null;
}
for(const [group,root] of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(z=>z==='not-a-part'||z==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 const M=graph(raw,q),G=M.sourceParsed,N=new Map(G.nodes.map(x=>[x.index,x])),hidden=new Set(G.hidden??[]);
 const em=new Map(),vm=new Map();
 let next=G.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 for(const [type,map]of [[14,new Map()],[16,em],[18,vm]]){
  const owner=n=>type===14?(N.get(n.values.shell)?.values.body||N.get(n.values.front_shell)?.values.body):n.values.owner;
  const seen=new Set();
  for(const n of G.nodes.filter(n=>n.type===type).sort((a,b)=>hidden.has(owner(a))-hidden.has(owner(b))||a.index-b.index)){
   const id=seen.has(n.values.node_id)?next++:n.values.node_id;seen.add(n.values.node_id);
   if(!hidden.has(owner(n)))map.set(id,n);
  }
 }
 for(const e of M.edges.values()){
  let c=e.curve,wrap=0;while(c.type==='trimmed'){c=c.basis;wrap++;}
  if(c.type!=='intersection'||c.surfaces.map(s=>s.type).sort().join('/')!=='bspline/plane')continue;
  const r={h,group,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node,wrap};
  const out=q=>pscope.push({...r,...q});
  const edge=em.get(e.id);let d=N.get(edge?.values.curve);
  for(let i=0;i<wrap&&d?.name==='TRIMMED_CURVE';i++)d=N.get(d.values.basis_curve);
  if(d?.name!=='INTERSECTION'||d.values.node_id!==c.node){out({status:'unsupported or unmatched raw EDGE carrier'});continue;}
  const ps=d.values.surface.map(k=>N.get(k));
  if(ps.map(x=>x?.name).sort().join('/')!=='B_SURFACE/PLANE'||!ps.every((p,i)=>p.values.node_id===c.surfaces[i].node)){
   out({status:'raw support binding disagrees'});continue;
  }
  const shell=N.get(edge.values.owner),p=N.get(edge.values.fin),f=N.get(p?.values.other);
  if(shell?.name!=='BODY'||p?.name!=='FIN'||f?.name!=='FIN'||p.values.sense!=='+'||f.values.sense!=='-'||
      f.values.other!==p.index||f.values.edge!==edge.index||p.values.edge!==edge.index){out({status:'raw same-BODY reciprocal FIN refusal'});continue;}
  const fins=[p,f],loops=fins.map(v=>ownLoop(N,v)),faces=loops.map(l=>N.get(l?.values.face));
  if(faces.some(a=>a?.name!=='FACE'||![a.values.shell,a.values.front_shell].some(k=>N.get(k)?.values.body===shell.index))){
   out({status:'raw owning LOOP/FACE refusal'});continue;
  }
  if(!d.values.surface.every(k=>faces.some(a=>a.values.surface===k))){
   out({status:'adjacent FACE support differs'});continue;
  }
  const bs=ps.find(x=>x.name==='B_SURFACE'),plane=ps.find(x=>x.name==='PLANE');
  const v=N.get(bs.values.nurbs)?.values;
  if(!v){out({status:'missing tensor basis'});continue;}
  const param=(m,k)=>[N.get(m)?.values.mult,bits(N.get(k)?.values.knots)];
  const data={type:bs.name,sense:bs.values.sense,controls:bits(N.get(v.bspline_vertices)?.values.vertices),dim:v.vertex_dim,rational:v.rational,
      degrees:[v.u_degree,v.v_degree],grid:[v.n_u_vertices,v.n_v_vertices],
      countKnots:[param(v.u_knot_mult,v.u_knots),param(v.v_knot_mult,v.v_knots)],
      closure:[v.u_closed,v.v_closed,v.u_periodic,v.v_periodic]};
  const tp=plane.values;
  const pl={type:plane.name,sense:tp.sense,p:bits(tp.pvec),n:bits(tp.normal),x:bits(tp.x_axis)};
  const li=i=>{const n=N.get(i);return n?.values.hvec?.[0]?[n.values.type,bits(n.values.hvec[0])]:null;};
  const verts=[f.values.vertex||0,p.values.vertex||0];
  const vv=verts.map(k=>N.get(k)),pts=vv.map(n=>N.get(n?.values.point));
  if(verts.some((k,i)=>k&&(vv[i]?.name!=='VERTEX'||pts[i]?.name!=='POINT'||vm.get(e.v?.[i])?.index!==k||
     JSON.stringify(M.vertices.get(e.v[i]).p)!==JSON.stringify(pts[i].values.pvec)))){
    out({status:'raw ordered VERTEX point refusal'});continue;
  }
  out({status:'bound same-BODY support pair',supports:[pl,data],degree:data.degrees,rational:data.rational,
      faces:faces.map((a,i)=>({face:a.values.node_id,surface:N.get(a.values.surface).values.node_id,
                              loop:loops[i].index,fin:fins[i].index,sense:fins[i].values.sense})),
      planeFirst:ps[0].name==='PLANE',vertexMode:verts[0]===verts[1]?(verts[0]?'same raw vertex':'vertexless'):verts.some(k=>!k)?'one missing vertex':'two distinct vertices',
      vertices:pts.map(x=>bits(x?.values.pvec)),start:li(d.values.start),end:li(d.values.end),edgeSense:e.sameSense});
 }
}
assert.equal(proof.size,0);
console.log(JSON.stringify(pscope.sort((a,b)=>a.h.localeCompare(b.h)||a.edge-b.edge)));
