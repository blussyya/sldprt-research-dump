// EXP-126: the contact along a blend contact edge, as contactEdge computes it, at N points of the
// spine between the edge's vertices: the ball's distance error (|contact - centre| - r), the foot's
// (u, v) against the support's knot range, and how far the contact moves from the previous point.
// Seeded as the fit seeds it (one cache, in order) and unseeded (a new cache each point).
// CONV picks the converter. usage: node contact1371.js <part> <edge id> [N]
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),Nt=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=Nt.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),e=M.edges.get(+process.argv[3]),N=+(process.argv[4]||100);
let c=e.curve;if(c.type==='trimmed')c=c.basis;
const [S1,S2]=c.surfaces,bb=S1.type==='blendBound'?S1:S2,Sp=bb===S1?S2:S1,b=bb.blend;
let i=b.surfaces.indexOf(Sp);if(i<0)i=bb.boundary-1;
const sup=b.surfaces[i],r=Math.abs(b.range[0]),t0=Date.now(),SP=F.spineOf(b,1e-8),sp=SP.curve,[lo,hi]=G.curveRange(sp);
console.log(`${R}\nedge ${e.id}: blend r ${r}, support ${i} (${sup.type}${sup.type==='bspline'?' '+sup.ctrl.length+'x'+sup.ctrl[0].length:''}), spine error ${SP.error.toExponential(3)}, range ${lo.toFixed(6)}..${hi.toFixed(6)}, ${((Date.now()-t0)/1000).toFixed(1)} s`);
const ur=sup.type==='bspline'?G.surfaceRange(sup):null;
if(ur)console.log('support knot range u',ur[0].map(x=>x.toFixed(6)).join('..'),'v',ur[1].map(x=>x.toFixed(6)).join('..'));
const P=e.v.map(v=>M.vertices.get(v).p),ts=P.map(p=>G.curveProject(sp,p).t);
console.log('vertices at spine t',ts.map(t=>t.toFixed(6)).join(', '),'off the spine pipe',P.map((p,k)=>(dist(p,G.curvePoint(sp,ts[k]))-r).toExponential(2)).join(', '));
function dist(a,b){return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);}
const a=Math.min(...ts),z=Math.max(...ts),cache=new Map();let prev=null,worst={seeded:0,fresh:0};
for(let k=0;k<=N;k++){const t=a+(z-a)*k/N,X=G.curvePoint(sp,t);
  const fs1=G.surfaceInverse(sup,X,cache.get(sup)),e1=G.surfaceEval(sup,fs1.u,fs1.v);cache.set(sup,{u:fs1.u,v:fs1.v});
  const fs2=G.surfaceInverse(sup,X),e2=G.surfaceEval(sup,fs2.u,fs2.v);
  const d1=dist(X,e1.p)-r,d2=dist(X,e2.p)-r,mv=prev?dist(prev,e1.p):0;prev=e1.p;
  worst.seeded=Math.max(worst.seeded,Math.abs(d1));worst.fresh=Math.max(worst.fresh,Math.abs(d2));
  const out=(u,v)=>ur?((u<ur[0][0]-1e-12||u>ur[0][1]+1e-12)?'u-out ':'')+((v<ur[1][0]-1e-12||v>ur[1][1]+1e-12)?'v-out':''):'';
  if(Math.abs(d1)>1e-9||Math.abs(d2)>1e-9||k%Math.max(1,Math.round(N/10))===0)
    console.log(`t ${t.toFixed(6)} seeded ${d1.toExponential(2)} (u ${fs1.u.toFixed(6)} v ${fs1.v.toFixed(6)} ${out(fs1.u,fs1.v)}) move ${mv.toExponential(2)} | fresh ${d2.toExponential(2)} (u ${fs2.u.toFixed(6)} v ${fs2.v.toFixed(6)} ${out(fs2.u,fs2.v)}) feet apart ${dist(e1.p,e2.p).toExponential(2)}`);}
console.log('worst |distance - r|: seeded',worst.seeded.toExponential(3),'fresh',worst.fresh.toExponential(3),`${((Date.now()-t0)/1000).toFixed(1)} s`);
