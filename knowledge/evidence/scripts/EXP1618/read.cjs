const K=JSON.parse(fs.readFileSync(process.env.CAPACITY));
const names=new Map(K.checked.filter(r=>r.faces.length).map(r=>[r.node,r]));
const sources=new Set([...names.values()].map(r=>r.h));
const records=[];
const sides=o=>[o.parm_1,o.parm_2];
function arr(N,u){return [N.get(u.knots)?.values.knots,N.get(u.knot_mult)?.values.mult];}
function match(x,y){return x?.length===y?.length&&x.every((z,i)=>Object.is(z,y[i]));}
function getVertex(N,n){
 const v=N.get(n),p=N.get(v?.values.point);
 assert(v?.name==='VERTEX'&&p?.name==='POINT'&&p.values.pvec?.every(Number.isFinite));
 return p.values.pvec;
}
function charts(P,M,N,f,R){
 const S=N.get(f.values.surface),baseSurface=N.get(S.values.surface),U=N.get(baseSurface.values.nurbs),D=N.get(baseSurface.values.data);
 assert(S.name==='OFFSET_SURF'&&baseSurface.name==='B_SURFACE'&&S.values.sense===baseSurface.values.sense&&U.index===R.node&&D.name==='SURFACE_DATA');
 const V=U.values, sx=N.get(V.u_knots).values.knots, sy=N.get(V.v_knots).values.knots.slice(0,V.n_v_knots);
 assert(match(D.values.original_uint,[sx[0],sx.at(-1)])&&match(D.values.original_vint,[sy[0],sy.at(-1)]));
 const body=N.get(f.values.shell)?.values.body??N.get(f.values.front_shell)?.values.body;
 const L=N.get(f.values.loop);
 assert(L?.name==='LOOP'&&L.values.face===f.index&&!L.values.next);
 const first=L.values.fin,seen=new Set();
 let i=first;
 while(true){
  assert(!seen.has(i)&&seen.size<4);seen.add(i);
  const F=N.get(i),E=N.get(F.values.edge),OF=N.get(F.values.other);
  const P=N.get(N.get(OF.values.loop)?.values.face),Q=N.get(P?.values.surface);
  assert(F.name==='FIN'&&F.values.loop===L.index&&OF.name==='FIN'&&OF.values.other===F.index&&OF.values.edge===E.index&&
        F.values.sense!==OF.values.sense&&E.name==='EDGE'&&!E.values.curve&&E.values.owner===body&&
        [P.values.shell,P.values.front_shell].some(x=>N.get(x)?.values.body===body)&&
        N.get(F.values.forward)?.values.backward===i&&N.get(F.values.backward)?.values.forward===i);
  const C=N.get(F.values.curve),C2=N.get(OF.values.curve),A=N.get(C?.values.basis_curve),A2=N.get(C2?.values.basis_curve);
  assert(C.name==='TRIMMED_CURVE'&&C2.name==='TRIMMED_CURVE'&&A.name==='SP_CURVE'&&A2.name==='SP_CURVE'&&
        A.values.surface===S.index&&A2.values.surface===Q.index);
  const B=N.get(A.values.b_curve),n=N.get(B?.values.nurbs),u=n.values;
  assert(B.name==='B_CURVE'&&n.name==='NURBS_CURVE'&&u.vertex_dim===2&&u.rational===false&&
        u.periodic===false&&u.closed===false);
  const w=N.get(u.bspline_vertices)?.values.vertices,[k,m]=arr(N,u);
  const [x,y]=[k.slice(0,u.n_knots),m.slice(0,u.n_knots)];
  const [kt,mt]=[k.slice(u.n_knots),m.slice(u.n_knots)];
  assert(w.length===u.n_vertices*2&&w.every(Number.isFinite)&&x.length===u.n_knots&&y.length===u.n_knots&&
        kt.length===mt.length&&kt.every(z=>z===null)&&mt.every(z=>z===0)&&
        x.every((z,j)=>Number.isFinite(z)&&(!j||x[j-1]<z))&&y.every(z=>Number.isInteger(z)&&z>0&&z<=u.degree+1)&&
        y[0]===u.degree+1&&y.at(-1)===u.degree+1&&y.reduce((a,b)=>a+b,0)===u.n_vertices+u.degree+1);
  const ownPts=[C.values.point_1,C.values.point_2],peerPts=[C2.values.point_1,C2.values.point_2];
  const nv=[F,OF].map(x=>getVertex(N,x.values.vertex));
  records.push({h:R.h,face:f.index,edge:E.index,fin:F.index,peer:F.values.other,peerFace:P.index,peerBasis:Q.name,
    ownTrim:C.index,ownSp:A.index,ownCurve:n.index,peerTrim:C2.index,peerSp:A2.index,ownPts,peerPts,nv,
    params:sides(C.values),bits:{count:u.n_knots,capacity:k.length,degree:u.degree},
    knots:x,mult:y,uv:w,original:[D.values.original_uint,D.values.original_vint],
    edgeTol:E.values.tolerance,operator:{offset:S.values.offset,sense:baseSurface.values.sense,n:[V.n_u_vertices,V.n_v_vertices],degree:[V.u_degree,V.v_degree],
        knots:[sx,sy],mult:[N.get(V.u_knot_mult).values.mult,N.get(V.v_knot_mult).values.mult.slice(0,V.n_v_knots)],
        controls:N.get(V.bspline_vertices).values.vertices},
    cylinder:Q.name==='CYLINDER'?{base:Q.values.pvec,axis:Q.values.axis,x:Q.values.x_axis,radius:Q.values.radius}:null,
    numeric:null,
    extended:[D.values.extended_uint,D.values.extended_vint]});
  if(Q.name==='CYLINDER'){
    const cell=records.at(-1),fs=M.faces.filter(x=>x.body===body&&x.surface.node===S.values.node_id&&x.id===f.values.node_id);
    assert.equal(fs.length,1);
    const cs=[...M.edges.values()].flatMap(e=>e.pcurves.filter(c=>c.face===fs[0].id&&c.curve.node===C.values.node_id&&c.curve.basis.node===A.values.node_id));
    assert.equal(cs.length,1);
    const curve=cs[0].curve,sd=cell.cylinder;
    assert(curve.basis.type==='spcurve'&&curve.basis.surface===fs[0].surface);
    const axis=G.unit(sd.axis);
    cell.numeric=cell.params.map(t=>{
      const uv=G.bsplineCurve(curve.basis.c2,t).p;
      if(uv.slice(0,2).some((x,i)=>x<cell.original[i][0]||x>cell.original[i][1]))return null;
      const d=G.sub(G.curvePoint(curve,t),sd.base);
      const m=G.surfaceEval(curve.basis.surface.basis,uv[0],uv[1]);
      return {radial:G.norm(G.sub(d,G.mul(axis,G.dot(d,axis))))-sd.radius,
              nativeSense:curve.basis.surface.basis.sense,
              nativeOffset:curve.basis.surface.d,N:G.cross(m.du,m.dv),P:m.p,uv:uv.slice(0,2)};
    });
  }
  i=F.values.forward;
  if(i===first)break;
 }
 assert(seen.size===3);
}
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ORI,name)),h=hash(raw),q=proof.get(h);
 if(!q||!sources.has(h))continue;sources.delete(h);
 const M=graph(raw,q),P=M.sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n]));
 for(const r of names.values()){
  if(r.h!==h)continue;
  for(const f of r.faces)charts(P,M,N,N.get(f.face),r);
 }
}
assert(sources.size===0&&records.length===6);
console.log(JSON.stringify(records.sort((a,b)=>a.h.localeCompare(b.h)||a.face-b.face||a.edge-b.edge)));
