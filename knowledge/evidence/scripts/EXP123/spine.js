// EXP-123 (NQ-077): fit a blend face's spine alone (spineOf) and measure the fitted spine against
// the two offset surfaces it is the intersection of, at 2,001 points: the distance from each, and
// the angle between their normals there. Also the spine's limits and chart. CONV picks the converter.
// usage: node spine.js <part> <face id>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),f=M.faces.find(x=>x.id===+process.argv[3]),b=f.surface;
const c=b.spine.type==='trimmed'?b.spine.basis:b.spine,[A,B]=c.surfaces,x=v=>v.toExponential(2);
console.log(`spine ${c.type}${c.node||''}: start ${c.start&&c.start.type} ${c.start&&JSON.stringify(c.start.p)}, end ${c.end&&c.end.type} ${c.end&&JSON.stringify(c.end.p)}; chart ${c.chart.length} points, ${c.chart.slice(1).reduce((s,q,i)=>s+G.dist(q,c.chart[i]),0).toExponential(3)} m`);
const sd=(s,p)=>{const r=G.surfaceInverse(s,p);const e=G.surfaceEval(s,r.u,r.v);return {d:G.dist(e.p,p),n:G.unit(G.cross(e.du,e.dv)),u:r.u,v:r.v};};
for(const q of c.chart){const a=sd(A,q),bb=sd(B,q);console.log(`  chart point: off A ${x(a.d)}, off B ${x(bb.d)}, normals ${(Math.acos(Math.min(1,Math.abs(G.dot(a.n,bb.n))))*180/Math.PI).toFixed(3)} deg`);}
const t0=Date.now(),SP=F.spineOf(b,1e-8);console.log(`spineOf: ${((Date.now()-t0)/1000).toFixed(1)} s, reported error ${x(SP.error)}, ${SP.curve.ctrl.length} control points`);
const [lo,hi]=G.curveRange(SP.curve);let worst={d:0};
for(let i=0;i<=2000;i++){const t=lo+(hi-lo)*i/2000,p=G.curvePoint(SP.curve,t),a=sd(A,p),bb=sd(B,p),d=Math.max(a.d,bb.d);
  if(d>worst.d)worst={d,i,t,a:a.d,b:bb.d,ang:Math.acos(Math.min(1,Math.abs(G.dot(a.n,bb.n))))*180/Math.PI,au:a.u,av:a.v,bu:bb.u,bv:bb.v};}
console.log(`fitted spine against the offsets: worst ${x(worst.d)} at sample ${worst.i} of 2000 (off A ${x(worst.a)}, off B ${x(worst.b)}, normals ${worst.ang.toFixed(3)} deg; A at (${worst.au.toFixed(4)}, ${worst.av.toFixed(4)}), B at (${worst.bu.toFixed(4)}, ${worst.bv.toFixed(4)}))`);
const rng=s=>s.type==='offset'?rng(s.basis):s.type==='bspline'?`u ${s.ku[s.du]}..${s.ku[s.ctrl.length]} v ${s.kv[s.dv]}..${s.kv[s.ctrl[0].length]}`:'';
console.log(`A ${A.type}${A.node||''} basis range ${rng(A)}; B ${B.type}${B.node||''} basis range ${rng(B)}`);
