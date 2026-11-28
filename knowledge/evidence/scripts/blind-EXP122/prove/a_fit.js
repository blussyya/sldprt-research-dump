// Part A edge 152: fit the edge with main (31a5f28) and with the seeded copy, and measure each fit
// against the exact edge (the SP_CURVE over the file's trim range) with an independent evaluator.
const Z=require('./nurbs.js'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const roots={main:'/home/user/solidworks-converters',seed:'/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed'};
const EDGE=+(process.argv[2]||152);
function truthOf(b){ // exact point function of the SP_CURVE, own evaluator
  if(b.surface.type!=='bspline')throw Error('truth: surface '+b.surface.type);
  return t=>{const q=Z.curve(b.c2,t);return Z.surface(b.surface,q[0],q[1]);};}
for(const [name,R] of Object.entries(roots)){
  const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit');
  const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
  const e=M.edges.get(EDGE),b=e.curve.basis,V=e.v.map(id=>M.vertices.get(id));
  const truth=truthOf(b);
  // evaluator cross-check
  let ev=0;for(let i=0;i<=1000;i++){const t=i/1000;ev=Math.max(ev,Z.dist(truth(t),G.curvePoint(b,t)));}
  const r=F.edgeCurve(e,b,V[0].p,V[1].p,{tolerance:1e-8,vertexTolerance:V.map(v=>v.tolerance)});
  const fit=t=>Z.curve(r.curve,t);
  const lo=Math.min(e.curve.t0,e.curve.t1),hi=Math.max(e.curve.t0,e.curve.t1);
  const H=Z.hausdorff(fit,Math.min(r.t0,r.t1),Math.max(r.t0,r.t1),truth,lo,hi,{n:4000});
  const s=fit(r.t0),f=fit(r.t1);
  console.log(`[${name}] evaluator agreement ${ev.toExponential(2)} m`);
  console.log(`[${name}] edgeCurve error ${r.error.toExponential(4)}  t0 ${r.t0} t1 ${r.t1}  ctrl ${r.curve.ctrl.length}`);
  console.log(`[${name}] fit start to v${e.v[0]} ${Z.dist(s,V[0].p).toExponential(4)}  fit end to v${e.v[1]} ${Z.dist(f,V[1].p).toExponential(4)}`);
  console.log(`[${name}] two-sided distance fit<->exact edge (trim range): fit->edge ${H.fToG.d.toExponential(4)} at t=${H.fToG.t}  edge->fit ${H.gToF.d.toExponential(4)} at t=${H.gToF.t}`);
  if(name==='main'){ // control: the same fit moved 3e-8 m along z must read about 3e-8 m (a little less on a helix)
    const sh=t=>{const p=fit(t);return [p[0],p[1],p[2]+3e-8];};
    const C=Z.hausdorff(sh,Math.min(r.t0,r.t1),Math.max(r.t0,r.t1),fit,Math.min(r.t0,r.t1),Math.max(r.t0,r.t1),{n:2000});
    console.log(`[control] main's fit vs itself moved 3e-8 m along z: ${C.max.toExponential(4)}; vs itself unmoved: ${Z.hausdorff(fit,Math.min(r.t0,r.t1),Math.max(r.t0,r.t1),fit,Math.min(r.t0,r.t1),Math.max(r.t0,r.t1),{n:2000}).max.toExponential(4)}`);
  }
}
