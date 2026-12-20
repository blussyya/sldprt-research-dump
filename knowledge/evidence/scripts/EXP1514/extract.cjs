const picks=new Map(fs.readFileSync(process.env.OFFSET_PRIOR,'utf8').trim().split('\n').map(x=>JSON.parse(x))
 .filter(x=>x.finite?.solved===65&&x.finite.inside===0&&x.finite.bad===0&&x.h.startsWith('f666f342')&&[1682,11522].includes(x.edge)).map(x=>[x.h+':'+x.edge,x]));
const partPins=new Set([...picks.values()].map(x=>x.h));
function bits(x){if(x==null)return null;if(Array.isArray(x))return x.map(bits);assert(Number.isFinite(x));const a=Buffer.alloc(8);a.writeDoubleLE(x);return a.toString('hex');}
for(const [group,root]of [['original',ORI],['net',NET]])for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,file)),h=hash(raw),q=proof.get(h);if(!q||q.group!==group||!partPins.has(h))continue;
 proof.delete(h);const M=graph(raw,q),N=new Map(M.sourceParsed.nodes.map(n=>[n.index,n]));
 for(const e of M.edges.values()){
  const prior=picks.get(h+':'+e.id);if(!prior)continue;
  let c=e.curve;while(c.type==='trimmed')c=c.basis;
  assert(c.type==='intersection'&&c.surfaces.map(s=>s.type).sort().join('/')==='offset/plane'&&prior.curve===c.node);
  const row={h,group,code:q.code,config:q.sel.selected,edge:e.id,curve:c.node};
  const candidates=M.sourceParsed.nodes.filter(k=>{
   if(k.name!=='EDGE'||k.values.node_id!==e.id)return false;
   let r=N.get(k.values.curve);while(r?.name==='TRIMMED_CURVE')r=N.get(r.values.basis_curve);
   return r?.name==='INTERSECTION'&&r.values.node_id===c.node&&r.values.surface.every((p,i)=>N.get(p).values.node_id===c.surfaces[i].node);
  });
  if(candidates.length!==1){console.log(JSON.stringify({...row,refuse:'raw EDGE not unique'}));continue;}
  const E=candidates[0],F=N.get(E.values.fin),Of=N.get(F.values.other);
  if(F?.name!=='FIN'||Of?.name!=='FIN'||F.values.sense!=='+'||Of.values.sense!=='-'||Of.values.other!==F.index||
     [F,Of].some(t=>t.values.edge&&t.values.edge!==E.index)){console.log(JSON.stringify({...row,refuse:'FIN binding'}));continue;}
  const V=[Of,F].map(f=>N.get(f.values.vertex));if(V.some(x=>x?.name!=='VERTEX')){console.log(JSON.stringify({...row,refuse:'no native vertex pair'}));continue;}
  const vp=V.map(v=>N.get(v.values.point));assert(vp.every(x=>x?.name==='POINT'));
  const P=vp.map(x=>x.values.pvec);
  assert(e.v.every((id,i)=>JSON.stringify(bits(M.vertices.get(id).p))===JSON.stringify(bits(P[i]))));
  const top=N.get(E.values.curve);let rc=top;
  while(rc.name==='TRIMMED_CURVE')rc=N.get(rc.values.basis_curve);
  const sign=s=>{assert(s==='+'||s==='-');return s==='+'?1:-1;};
  const sense=sign(top.values.sense)*(top.name==='TRIMMED_CURVE'?sign(N.get(top.values.basis_curve).values.sense):1);
  assert((sense===1)===e.sameSense);
  const sup=rc.values.surface.map(i=>N.get(i)),off=sup.find(n=>n.name==='OFFSET_SURF'),plane=sup.find(n=>n.name==='PLANE'),base=N.get(off.values.surface);
  if(base?.name!=='B_SURFACE'){console.log(JSON.stringify({...row,refuse:'non-B-spline base'}));continue;}
  const m=N.get(base.values.nurbs).values;
  if(m.rational||m.u_periodic||m.v_periodic||m.u_closed||m.v_closed||m.vertex_dim!==3){
   console.log(JSON.stringify({...row,refuse:'rational, closed, or non-3D basis'}));continue;
  }
  assert(base.values.sense==='+'||base.values.sense==='-');
  const offset=c.surfaces.find(s=>s.type==='offset'),s=c.surfaces.find(s=>s.type==='plane');
  const uv=P.map(p=>{const x=G.surfaceInverse(offset,p);return [x.u,x.v];});
  const free=prior.finite.free,root=1-free;
  const a=uv[0][free],b=uv[1][free];let w=uv[0][root];const seeds=[];
  for(let j=0;j<=64;j++){
    const t=a+(b-a)*j/64,at=(w)=>free===0?[t,w]:[w,t];let i=0;
    for(;i<30;i++){
     const z=G.surfaceEval(offset,...at(w)),f=G.dot(G.sub(z.p,s.p),s.n),d=G.dot(root===0?z.du:z.dv,s.n);
     if(Math.abs(f)<1e-14)break;
     if(!Number.isFinite(d)||Math.abs(d)<1e-12)break;
     w-=f/d;
    }
    seeds.push([t,w]);
  }
  if(seeds.some(x=>x.some(v=>!Number.isFinite(v)))){console.log(JSON.stringify({...row,refuse:'finite numeric seed'}));continue;}
  const knots=(m,k)=>[N.get(m).values.mult,bits(N.get(k).values.knots)];
  const orient={ordered:sup.map(s=>s.name),sense:sup.map(s=>sign(s.values.sense)),edge:sense};
  const stored={orient,degrees:[m.u_degree,m.v_degree],grid:[m.n_u_vertices,m.n_v_vertices],
    controls:bits(N.get(m.bspline_vertices).values.vertices),countKnots:[knots(m.u_knot_mult,m.u_knots),knots(m.v_knot_mult,m.v_knots)],
    normal:bits(plane.values.normal),origin:bits(plane.values.pvec),d:bits(off.values.offset*(base.values.sense==='-'?-1:1)),
    vertices:P.map(bits),nativeUv:uv.map(bits),vertexTolerances:V.map(v=>bits(v.values.tolerance)),edgeTolerance:bits(E.values.tolerance),
    bodyResolution:bits(N.get(E.values.owner)?.values.res_linear)};
  const witness=c.chart.slice(1,-1).map(p=>{
    try{const x=G.surfaceInverse(offset,p);return [free===0?x.u:x.v,bits(p)];}
    catch{return null;}
  });
  console.log(JSON.stringify({...row,free,seeds,stored,witness,prior:{withinChart:prior.finite.inside,endpointMetres:prior.finite.orderedError},
      nativeDigest:hash(Buffer.from(JSON.stringify(stored)))}));
 }
}
