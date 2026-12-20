{
const H='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b';
const out=[];
const same=(a,b)=>a.length===b.length&&a.every((x,i)=>Object.is(x,b[i]));
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),q=proof.get(h);
 if(h!==H||!q)continue;
 proof.delete(h);assert(q.sel.selected===0&&q.code===8000);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n]));
 const face=N.get(6253),offset=N.get(face.values.surface),surface=N.get(offset.values.surface);
 assert(face.name==='FACE'&&offset.name==='OFFSET_SURF'&&surface.name==='B_SURFACE');
 const tn=N.get(surface.values.nurbs),d=tn.values;
 const region=N.get(surface.values.data);
 assert(region.name==='SURFACE_DATA'&&d.rational&&d.vertex_dim===4&&!d.u_closed&&!d.v_closed&&!d.u_periodic&&!d.v_periodic);
 const counts=[d.n_u_knots,d.n_v_knots],
  ks=[d.u_knots,d.v_knots].map((k,i)=>N.get(k).values.knots.slice(0,counts[i])),
  ms=[d.u_knot_mult,d.v_knot_mult].map((k,i)=>N.get(k).values.mult.slice(0,counts[i]));
 assert(same(region.values.original_uint,[ks[0][0],ks[0].at(-1)])&&same(region.values.original_vint,[ks[1][0],ks[1].at(-1)]));
 for(const idx of [7023,7055]){
   const e=N.get(idx),a=N.get(e.values.fin),b=N.get(a.values.other);
   const own=[a,b].find(x=>N.get(x.values.loop)?.values.face===face.index),peer=own===a?b:a;
   const qf=N.get(N.get(peer.values.loop)?.values.face),pc=N.get(qf.values.surface);
   const wrap=N.get(own.values.curve),sp=N.get(wrap.values.basis_curve),sk=N.get(sp.values.b_curve),nk=N.get(sk.values.nurbs).values;
   const owner=f=>[f.values.shell,f.values.front_shell].map(i=>N.get(i)?.values.body??0).find(Boolean);
   assert(pc.name==='CYLINDER'&&e.name==='EDGE'&&!e.values.curve&&a.name==='FIN'&&b.name==='FIN'&&
          a.values.sense==='+'&&b.values.sense==='-'&&a.values.other===b.index&&b.values.other===a.index&&
          a.values.edge===e.index&&b.values.edge===e.index&&
          owner(face)===e.values.owner&&owner(qf)===e.values.owner&&sp.values.surface===offset.index);
   assert(wrap.name==='TRIMMED_CURVE'&&sp.name==='SP_CURVE'&&sk.name==='B_CURVE'&&nk.vertex_dim===2&&!nk.rational);
   const chart={degree:nk.degree,knots:N.get(nk.knots).values.knots.slice(0,nk.n_knots),
        mult:N.get(nk.knot_mult).values.mult.slice(0,nk.n_knots),ctrl:N.get(nk.bspline_vertices).values.vertices};
   const f0=M.faces.find(f=>f.id===face.values.node_id&&f.body===owner(face));
   const r=[...M.edges.values()].flatMap(e=>e.pcurves).find(x=>x.face===f0.id&&x.curve.node===wrap.values.node_id&&x.curve.basis.node===sp.values.node_id);
   assert(r&&r.curve.basis.surface===f0.surface);
   const F0=pc.values.pvec,A=pc.values.axis;
   const params=[wrap.values.parm_1,wrap.values.parm_2];
   const numeric=params.map(t=>{
        const uv=G.bsplineCurve(r.curve.basis.c2,t).p.slice(0,2),base=G.surfaceEval(f0.surface.basis,uv[0],uv[1]);
        const y=G.curvePoint(r.curve,t),delta=G.sub(y,F0),axis=G.unit(A);
        return {uv,normal:G.cross(base.du,base.dv),base:base.p,correctSense:f0.surface.basis.sense,
            cylinderRadial:G.norm(G.sub(delta,G.mul(axis,G.dot(delta,axis))))-pc.values.radius};
   });
   out.push({h,face:face.index,edge:e.index,ownFin:own.index,peerFin:peer.index,cylinder:pc.index,
      surfaceIndex:surface.index,chartIndex:sk.index,basisSense:surface.values.sense,offsetSense:offset.values.sense,
      chartCurveSense:sk.values.sense,offsetMetres:offset.values.offset,
      ks,ms,degree:[d.u_degree,d.v_degree],count:[d.n_u_vertices,d.n_v_vertices],
      controls:N.get(d.bspline_vertices).values.vertices,chart,params,numeric,
      axis:A,origin:F0,radius:pc.values.radius});
 }
}
assert(out.length===2);
console.log(JSON.stringify(out));
}
