// 5f8e9db3 edge 272 (a plane SP_CURVE whose 2D curve is closed): which half of the curve main's and the
// seeded copy's spcurveEdge return, against the file's trim. Plus part A's projection grid, to see why the
// unseeded projection on edge 152 lands a turn away.
const fs=require('fs'),path=require('path');
const dir='/home/user/sldprt-research-dump/test files online';
const file=fs.readdirSync(dir).map(y=>path.join(dir,y)).filter(d=>fs.statSync(d).isDirectory()).flatMap(d=>fs.readdirSync(d).map(f=>path.join(d,f))).find(f=>path.basename(f).startsWith('5f8e9db3'));
const f=x=>x.toExponential(3);
for(const [name,R] of [['main','/home/user/solidworks-converters'],['seed','/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed']]){
  const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit');
  const M=N.build(S.readBrep(fs.readFileSync(file)).parsed),e=M.edges.get(272),b=e.curve.basis,V=e.v.map(id=>M.vertices.get(id));
  if(name==='main'){console.log('edge 272 surface',b.surface.type,'trim',e.curve.t0,e.curve.t1,'2D range',G.curveRange(b),'2D start-end gap (3D)',f(G.dist(G.curvePoint(b,0),G.curvePoint(b,1))),'vertices',e.v,'tol',V.map(v=>v.tolerance));}
  const r=F.edgeCurve(e,b,V[0].p,V[1].p,{tolerance:1e-8,vertexTolerance:V.map(v=>v.tolerance)});
  // the fit is exact on a plane: its curve is the 2D curve mapped, run over [t0,t1]. Midpoint test: is the
  // middle of the returned range inside the trim range?
  const mid=(r.t0+r.t1)/2,tl=Math.min(e.curve.t0,e.curve.t1),th=Math.max(e.curve.t0,e.curve.t1);
  console.log(`[${name}] edgeCurve t0 ${r.t0} t1 ${r.t1} error ${r.error}; returned range [${Math.min(r.t0,r.t1).toFixed(6)}, ${Math.max(r.t0,r.t1).toFixed(6)}] vs trim [${tl.toFixed(6)}, ${th.toFixed(6)}]: midpoint ${mid.toFixed(4)} ${mid>=tl&&mid<=th?'inside':'OUTSIDE'} the trim; ends to vertices ${f(G.dist(G.bsplineCurve(r.curve,r.t0).p,V[0].p))}, ${f(G.dist(G.bsplineCurve(r.curve,r.t1).p,V[1].p))}`);
}
{const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval');
 const M=N.build(S.readBrep(fs.readFileSync('/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT')).parsed);
 const e=M.edges.get(152),b=e.curve.basis,p=M.vertices.get(161).p,Ng=Math.max(64,b.c2.ctrl.length*16);
 const g=[];for(let i=0;i<=Ng;i++)g.push({t:i/Ng,d:G.dist(G.curvePoint(b,i/Ng),p)});g.sort((x,y)=>x.d-y.d);
 console.log(`part A edge 152: grid of ${Ng} samples over ${(0.109262/7.84e-3).toFixed(1)} turns; nearest samples to v161:`,g.slice(0,3).map(x=>`t=${x.t.toFixed(4)} d=${f(x.d)}`).join(', '),'; trim start',e.curve.t0);}
// how far apart the two halves of edge 272's closed curve are (main's half vs the trim's half)
{const R='/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),Z=require('./nurbs.js');
 const M=N.build(S.readBrep(fs.readFileSync(file)).parsed),e=M.edges.get(272),b=e.curve.basis;
 const H=Z.hausdorff(t=>G.curvePoint(b,t),0,e.curve.t0,t=>G.curvePoint(b,t),e.curve.t0,1,{n:2000,poly:20000,h:2e-5});
 console.log('edge 272: main\'s half [0, parm_1] vs the trim half [parm_1, 1]: largest distance from one to the other',f(H.max),'m');}
