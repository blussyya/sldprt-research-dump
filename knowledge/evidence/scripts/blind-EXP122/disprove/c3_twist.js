// Part B, edge 6075: its 2D curve has u = -2.7e-17, just below the basis's u range [0, 1]. In
// bsplineSurface (src/geom/eval.js) a point outside the range in both u and v gets no twist term
// (the `b&&!a` / `a&&!b` tests), so this curve is evaluated on the tangent extension without the twist,
// while edge 6080 (u = 1 exactly) gets the twist. Evaluate 6075 with u snapped to 0 (twist on) and see
// where its end lands against vertex 6150 and how it follows the cylinder fin. Also edge 6080 with and
// without the twist, as the control for "the twist extension is the one the vertex was made with".
const R='/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const nearest=(f,lo,hi,q)=>{let bt=lo,bd=Infinity;for(let k=0;k<=600;k++){const t=lo+(hi-lo)*k/600,d=G.dist(f(t),q);if(d<bd){bd=d;bt=t;}}
  let h=(hi-lo)/600;for(let k=0;k<70;k++){for(const x of [bt-h,bt+h]){if(x<lo||x>hi)continue;const d=G.dist(f(x),q);if(d<bd){bd=d;bt=x;}}h/=2;}return {t:bt,d:bd};};
const v6150=M.vertices.get(6150).p;
for(const id of [6075,6080]){const e=M.edges.get(id),pc=e.pcurves.find(p=>(p.curve.type==='trimmed'?p.curve.basis:p.curve).surface.type==='offset');
  const c=pc.curve.type==='trimmed'?pc.curve.basis:pc.curve,off=c.surface,bas=off.basis,[[u0,u1],[v0,v1]]=G.surfaceRange(bas);
  const oth=e.pcurves.find(p=>p!==pc),oc=oth.curve.type==='trimmed'?oth.curve.basis:oth.curve,[oa,ob]=G.curveRange(oc);
  const [ta,tb]=G.curveRange(c);
  const variants={asRead:t=>G.curvePoint(c,t),
    uSnapped:t=>{const q=G.curvePoint(c.c2,t);const u=Math.abs(q[0]-u0)<1e-12?u0:Math.abs(q[0]-u1)<1e-12?u1:q[0];return G.surfaceEval(off,u,q[1]).p;},
    // twist off everywhere: tangent extension in v with the edge's own du
    noTwist:t=>{const q=G.curvePoint(c.c2,t),uc=Math.min(u1,Math.max(u0,q[0])),vc=Math.min(v1,Math.max(v0,q[1])),e0=G.bsplineSurface(bas,uc,vc);
      const p=G.add(e0.p,G.add(G.mul(e0.du,q[0]-uc),G.mul(e0.dv,q[1]-vc))),d=bas.sense===-1?-off.d:off.d;return G.add(p,G.mul(G.unit(G.cross(e0.du,e0.dv)),d));}};
  console.log('\nedge',id,'2D u at ends',G.curvePoint(c.c2,ta)[0],G.curvePoint(c.c2,tb)[0],'u range',u0,u1,'v range',v0,v1,'other fin on',oc.surface.type);
  for(const [k,f] of Object.entries(variants)){
    const end=Math.min(G.dist(f(ta),v6150),G.dist(f(tb),v6150)),foot=nearest(f,ta,tb,v6150).d;
    let inR=0,outR=0;for(let i=0;i<=200;i++){const t=ta+(tb-ta)*i/200,v=G.curvePoint(c.c2,t)[1],d=nearest(s=>G.curvePoint(oc,s),oa,ob,f(t)).d;if(v>=v0&&v<=v1)inR=Math.max(inR,d);else outR=Math.max(outR,d);}
    console.log(' ',k.padEnd(9),'end to vertex 6150',end.toExponential(3),'(vertex tol',M.vertices.get(6150).tolerance.toExponential(3)+')','foot',foot.toExponential(3),'| to other fin: in range',inR.toExponential(2),'past range',outR.toExponential(2));
  }
  // the fit with u snapped: what the converter would report
  if(id===6075){const c2={...c,c2:{...c.c2,ctrl:c.c2.ctrl.map(q=>[Math.abs(q[0])<1e-12?0:q[0],q[1],q[2]])}};
    const r=F.edgeCurve(e,c2,M.vertices.get(e.v[0]).p,M.vertices.get(e.v[1]).p,{tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance)});
    const r0=F.edgeCurve(e,c,M.vertices.get(e.v[0]).p,M.vertices.get(e.v[1]).p,{tolerance:1e-8,vertexTolerance:e.v.map(v=>M.vertices.get(v).tolerance)});
    console.log('  fit error as read',r0.error.toExponential(3),'; with the 2D u snapped to 0',r.error.toExponential(3));}
}
// the cylinder fin of 6075 against the vertex, and the point where 6080's offset curve ends
const e=M.edges.get(6075),oth=e.pcurves.find(p=>(p.curve.type==='trimmed'?p.curve.basis:p.curve).surface.type==='cylinder'),oc=oth.curve.type==='trimmed'?oth.curve.basis:oth.curve;
console.log('\ncylinder fin of 6075: nearest approach to vertex 6150',nearest(t=>G.curvePoint(oc,t),...G.curveRange(oc),v6150).d.toExponential(3));
