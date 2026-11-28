// Part A edge 152: main's projection of each vertex vs the file's trim parameters.
const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const e=M.edges.get(152),c=e.curve,b=c.basis;
const V=e.v.map(id=>M.vertices.get(id));
// arc length along the 3D image between two parameters (dense trapezoid on point distances)
const arc=(x,y)=>{const n=20000;let L=0,prev=G.curvePoint(b,x);for(let i=1;i<=n;i++){const q=G.curvePoint(b,x+(y-x)*i/n);L+=G.dist(prev,q);prev=q;}return L;};
console.log('total 3D length of basis',arc(0,1));
const trimFor=[c.t0,c.t1];  // edge sameSense true, basisSense 1: v[0]<->parm_1, v[1]<->parm_2
for(let i=0;i<2;i++){
  const p=V[i].p,pr=G.curveProject(b,p);
  const tt=trimFor[i],dt=G.dist(G.curvePoint(b,tt),p);
  console.log(`end ${i} vertex ${e.v[i]} tol ${V[i].tolerance.toExponential(3)}`);
  console.log(`  projection t=${pr.t} d=${pr.d.toExponential(4)}`);
  console.log(`  trim       t=${tt} d=${dt.toExponential(4)}  (stored point_${i+1} to vertex ${G.dist(i?c.p1:c.p0,p).toExponential(3)}, stored point to curve(trim) ${G.dist(i?c.p1:c.p0,G.curvePoint(b,tt)).toExponential(3)})`);
  console.log(`  arc length between projection and trim ${arc(Math.min(pr.t,tt),Math.max(pr.t,tt)).toExponential(4)} m`);
}
// how far apart neighbouring turns are near the end: sample distance from vertex 1 along the curve, list local minima
const p=V[1].p,n=200000;let prev=null,prev2=null,mins=[];
for(let i=0;i<=n;i++){const t=i/n,d=G.dist(G.curvePoint(b,t),p);if(prev2!==null&&prev.d<prev2.d&&prev.d<=d)mins.push(prev);prev2=prev;prev={t:(i-1)/n,d};prev={t,d};}
// redo correctly
mins=[];let ds=[];for(let i=0;i<=n;i++)ds.push(G.dist(G.curvePoint(b,i/n),p));
for(let i=1;i<n;i++)if(ds[i]<ds[i-1]&&ds[i]<=ds[i+1])mins.push({t:i/n,d:ds[i]});
if(ds[n]<ds[n-1])mins.push({t:1,d:ds[n]});
console.log('local minima of |C(t)-vertex1| over the basis (t, d):');mins.sort((a,b)=>a.d-b.d).slice(0,6).forEach(m=>console.log('  ',m.t.toFixed(6),m.d.toExponential(4)));
// samples per turn in curveProject's grid: N=max(64,nctrl*16)
console.log('curveProject grid N',Math.max(64,b.c2.ctrl.length*16));
// u,v of the 2D curve
console.log('c2 ctrl',JSON.stringify(b.c2.ctrl),'knots',JSON.stringify(b.c2.knots));
