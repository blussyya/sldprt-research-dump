// Part A edge 152, seeded copy: denser independent check, against the exact edge between the
// vertices' feet (trim start, which is on vertex 161 to 7e-19 m, and the foot of vertex 157).
const Z=require('./nurbs.js'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const R='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit');
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const e=M.edges.get(152),b=e.curve.basis,V=e.v.map(id=>M.vertices.get(id));
const truth=t=>{const q=Z.curve(b.c2,t);return Z.surface(b.surface,q[0],q[1]);};
// own foot of vertex 157 near t=1: golden section on [0.999,1] with own evaluator
let lo=0.999,hi=1;const g=(Math.sqrt(5)-1)/2;for(let k=0;k<200;k++){const x1=hi-g*(hi-lo),x2=lo+g*(hi-lo);if(Z.dist(truth(x1),V[1].p)<Z.dist(truth(x2),V[1].p))hi=x2;else lo=x1;}
const foot=(lo+hi)/2;console.log('own foot of v157',foot,'d',Z.dist(truth(foot),V[1].p).toExponential(4));
const r=F.edgeCurve(e,b,V[0].p,V[1].p,{tolerance:1e-8,vertexTolerance:V.map(v=>v.tolerance)});
const fit=t=>Z.curve(r.curve,t);
const H=Z.hausdorff(fit,r.t0,r.t1,truth,e.curve.t0,foot,{n:40000,poly:200000});
console.log(`seeded fit: converter error ${r.error.toExponential(4)}; independent fit->edge ${H.fToG.d.toExponential(4)} (t=${H.fToG.t}), edge->fit ${H.gToF.d.toExponential(4)} (t=${H.gToF.t}), bar 1e-8`);
