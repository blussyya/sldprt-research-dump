// Part B edge 6075, follow-up: the 2D curve's u is -2.7e-17, a hair outside the basis's u range [0,1].
// Does that change the converter's own extension past v0, and where does each end land against the
// other fin (the cylinder SP_CURVE of face 6272), whose end is exact (a cylinder needs no extension)?
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2015/0739c559_[HEAD-COVR-MIL1-COMN-00] Facemask & Mouthguard (Master).SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const e=M.edges.get(6075),c=e.curve,b=c.basis,off=b.surface,q=off.basis,V=e.v.map(id=>M.vertices.get(id)),P1=V[1].p;
const f=x=>x.toExponential(3),dist=G.dist;
const lo=Math.min(c.t0,c.t1),hi=Math.max(c.t0,c.t1),uvEnd=G.bsplineCurve(b.c2,lo).p;
console.log('2D control points (u, v):',JSON.stringify(b.c2.ctrl.map(p=>p.slice(0,2))));
const cf=e.pcurves.find(pc=>pc.face===6272).curve,cylEnd=G.curvePoint(cf.basis,cf.t0);   // the cylinder fin's end at v6150 (parm_1)
console.log('cylinder fin end (parm_1) to v6150',f(dist(cylEnd,P1)));
// the converter's basis evaluation at the end, with u as stored and with u snapped into the range
for(const u of [uvEnd[0],0,1e-17,1e-12]){const s=G.surfaceEval(q,u,uvEnd[1]),o=G.surfaceEval(off,u,uvEnd[1]).p;
  console.log(`u=${u}: basis du=[${s.du.map(x=>x.toExponential(4))}]  offset end to v6150 ${f(dist(o,P1))}, to cylinder fin end ${f(dist(o,cylEnd))}`);}
// the same 2D curve with u snapped to 0 (a copy; the converter is untouched)
const snapped={...b,c2:{...b.c2,ctrl:b.c2.ctrl.map(p=>[0,p[1],p[2]])}};
let mx=0;for(let i=0;i<=200;i++){const t=lo+(hi-lo)*i/200;if(G.bsplineCurve(snapped.c2,t).p[1]>=q.kv[q.dv])mx=Math.max(mx,dist(G.curvePoint(snapped,t),G.curvePoint(b,t)));}
console.log('snapped vs stored, in-range points: max',f(mx),'m');
for(const [name,k] of [['stored u',b],['u snapped to 0',snapped]]){
  const pr=G.curveProject(k,P1),end=G.curvePoint(k,lo);
  const r=F.edgeCurve(e,k,V[0].p,V[1].p,{tolerance:1e-8,vertexTolerance:V.map(v=>v.tolerance)});
  console.log(`[main Fit.edgeCurve, ${name}] error ${f(r.error)}; projection of v6150 d ${f(pr.d)} t ${pr.t}; curve end to v6150 ${f(dist(end,P1))}, to cylinder fin end ${f(dist(end,cylEnd))}; fit end to v6150 ${f(dist(G.bsplineCurve(r.curve,r.t1).p,P1))}`);}
// the whole stretch past v0: snapped (twisted tangent extension) vs the cylinder fin, point by point.
// cylinder fin points: nearest by a fine scan + golden refinement on the fin
const near=(X)=>{let bt=0,bd=Infinity;for(let i=0;i<=2000;i++){const t=i/2000,d=dist(G.curvePoint(cf.basis,t),X);if(d<bd){bd=d;bt=t;}}
  let a=Math.max(0,bt-1/2000),z=Math.min(1,bt+1/2000);for(let k=0;k<100;k++){const m1=a+(z-a)*0.382,m2=a+(z-a)*0.618;if(dist(G.curvePoint(cf.basis,m1),X)<dist(G.curvePoint(cf.basis,m2),X))z=m2;else a=m1;}
  return dist(G.curvePoint(cf.basis,(a+z)/2),X);};
console.log('distance from the offset fin to the cylinder fin along the edge (edge tolerance',e.tolerance+'):');
for(let i=0;i<=10;i++){const t=lo+(hi-lo)*i/10,v=G.bsplineCurve(b.c2,t).p[1];console.log(`  t ${t.toFixed(5)} v ${v.toFixed(7)}${v<q.kv[q.dv]?' past v0':'        '}  stored u ${f(near(G.curvePoint(b,t)))}  snapped u ${f(near(G.curvePoint(snapped,t)))}`);}
