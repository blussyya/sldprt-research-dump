// 5f8e9db3 edge 272 (a closed planar SP_CURVE, end vertex at its seam): main's and the seeded fit's
// span, measured against the edge's other fin (B-surface face 447) over the span the fit runs,
// t0 -> t1, not the whole curve. Control: the trim's own span [0.5002, 1] on the same check.
const R='/home/user/solidworks-converters',SEED='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),F2=require(SEED+'/src/brep/fit'),fs=require('fs'),path=require('path');
const root='/home/user/sldprt-research-dump/test files online';let file;
for(const y of fs.readdirSync(root))if(fs.statSync(path.join(root,y)).isDirectory())for(const f of fs.readdirSync(path.join(root,y)))if(f.startsWith('5f8e9db3'))file=path.join(root,y,f);
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed),e=M.edges.get(+(process.argv[2]||272));
const c=e.curve.basis,other=e.pcurves.find(pc=>pc.curve.basis!==c),oc=other.curve.basis,oa=Math.min(other.curve.t0,other.curve.t1),ob=Math.max(other.curve.t0,other.curve.t1);   // the other fin over its own trim only: its 2D curve is closed too
const toOther=q=>{let bt=oa,bd=Infinity;for(let k=0;k<=2000;k++){const t=oa+(ob-oa)*k/2000,d=G.dist(G.curvePoint(oc,t),q);if(d<bd){bd=d;bt=t;}}
  let h=(ob-oa)/2000;for(let k=0;k<60;k++){for(const x of [bt-h,bt+h]){if(x<oa||x>ob)continue;const d=G.dist(G.curvePoint(oc,x),q);if(d<bd){bd=d;bt=x;}}h/=2;}return bd;};
const check=(lab,curve,t0,t1)=>{let mx=0,L=0,p=G.curvePoint(curve,t0);for(let k=0;k<=200;k++){const q=G.curvePoint(curve,t0+(t1-t0)*k/200);if(k)L+=G.dist(p,q);p=q;mx=Math.max(mx,toOther(q));}
  console.log(lab.padEnd(6),'t',t0.toFixed(6),'->',t1.toFixed(6),'length',(L*1e3).toFixed(4)+'mm','max distance to the other fin (face '+other.face+')',mx.toExponential(3),'(edge tol',e.tolerance+')');};
check('trim',c,e.curve.t0,e.curve.t1);
const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,vt=e.v.map(v=>M.vertices.get(v).tolerance);
for(const [lab,FF] of [['main',F],['seed',F2]]){const r=FF.edgeCurve(e,c,p0,p1,{tolerance:1e-8,vertexTolerance:vt});check(lab,r.curve,r.t0,r.t1);console.log('       reported error',r.error,'runs with the curve:',r.t1>r.t0,'(edge sameSense',e.sameSense+')');}
// optional: a span to check by hand, e.g. the nearer foot's: node a5_edge272.js 6 0.99988 0.35848
if(process.argv[3]){const r=F.edgeCurve(e,c,p0,p1,{tolerance:1e-8,vertexTolerance:vt});
  const a=+process.argv[3],b=+process.argv[4];check('given',c,a,b);
  // a fit pinned to the vertices over the given span: the image of the SP_CURVE from a to b
  const t0=G.curveProject(c,p0,a),t1=G.curveProject(c,p1,b);console.log('       nearest-foot distances at the given ends',G.dist(G.curvePoint(c,a),p0).toExponential(3),G.dist(G.curvePoint(c,b),p1).toExponential(3));}
