// Independent check of edge 152's fits (part A), main and seeded: distance both ways between the fit
// and the exact SP_CURVE image (evaluated by my own Cox-de Boor NURBS code, not src/geom/eval.js), and
// distance from the fit to the edge's other fin (the 401-point SP_CURVE on cylinder face 27), which is
// independent geometry on another surface. Control: main's fit must show the wrong coil (~4.5e-4 m).
// node a4_check152.js [edge]
const R='/home/user/solidworks-converters',SEED='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/conv-seed';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),F2=require(SEED+'/src/brep/fit'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed),ID=+(process.argv[2]||152),e=M.edges.get(ID);
// --- my own NURBS evaluation (Cox-de Boor recursion, no shared code) ---
function Nb(U,i,p,t){if(t<U[i]||t>U[i+p+1])return 0;if(p===0){const last=U[U.length-1];return (t>=U[i]&&t<U[i+1])||(t===last&&U[i]<t&&U[i+1]===last)?1:0;}
  let a=0,b=0;const d1=U[i+p]-U[i],d2=U[i+p+1]-U[i+1];if(d1)a=(t-U[i])/d1*Nb(U,i,p-1,t);if(d2)b=(U[i+p+1]-t)/d2*Nb(U,i+1,p-1,t);return a+b;}
function curve2(c,t){let x=0,y=0,w=0;for(let i=0;i<c.ctrl.length;i++){const n=Nb(c.knots,i,c.degree,t);if(!n)continue;const wi=c.weights?c.weights[i]:1;x+=n*wi*c.ctrl[i][0];y+=n*wi*c.ctrl[i][1];w+=n*wi;}return [x/w,y/w];}
function surf(s,u,v){if(s.type!=='bspline')return G.surfaceEval(s,u,v).p;   // only the B-surface is re-implemented
  const P=[0,0,0];let W=0;for(let i=0;i<s.ctrl.length;i++){const a=Nb(s.ku,i,s.du,u);if(!a)continue;for(let j=0;j<s.ctrl[0].length;j++){const b=Nb(s.kv,j,s.dv,v);if(!b)continue;
    const w=s.weights?s.weights[i][j]:1,q=s.ctrl[i][j];P[0]+=a*b*w*q[0];P[1]+=a*b*w*q[1];P[2]+=a*b*w*q[2];W+=a*b*w;}}return [P[0]/W,P[1]/W,P[2]/W];}
const img=(c,t)=>{const q=curve2(c.c2,t);return surf(c.surface,q[0],q[1]);};
const nearestOn=(f,q,lo,hi,t)=>{let h=(hi-lo)/50,bt=t,bd=G.dist(f(t),q);for(let k=0;k<80;k++){for(const x of [bt-h,bt+h]){if(x<lo||x>hi)continue;const d=G.dist(f(x),q);if(d<bd){bd=d;bt=x;}}h/=2;}return {t:bt,d:bd};};
const c=(e.curve.type==='trimmed'?e.curve.basis:e.curve),other=e.pcurves.find(pc=>(pc.curve.type==='trimmed'?pc.curve.basis:pc.curve)!==c),oc=other.curve.type==='trimmed'?other.curve.basis:other.curve;
console.log('edge',ID,'SP_CURVE surface',c.surface.type,'deg',c.surface.du,c.surface.dv,'rational',!!c.surface.weights,'; other fin face',other.face,oc.surface.type,'n',oc.c2.ctrl.length);
// own-evaluator control: my image vs eval.js at 11 points
let ctl=0;for(let k=0;k<=10;k++){const t=k/10;ctl=Math.max(ctl,G.dist(img(c,t),G.curvePoint(c,t)));}console.log('control: own NURBS evaluator vs eval.js, max',ctl.toExponential(2));
const p0=M.vertices.get(e.v[0]).p,p1=M.vertices.get(e.v[1]).p,vt=e.v.map(v=>M.vertices.get(v).tolerance||0);
for(const [lab,FF] of [['main',F],['seed',F2]]){
  const r=FF.edgeCurve(e,c,p0,p1,{tolerance:1e-8,vertexTolerance:vt}),fit=t=>G.curvePoint(r.curve,t),[fa,fb]=G.curveRange(r.curve);
  // the SP_CURVE span the fit claims: ends of the fit projected on the SP_CURVE by a dense search
  const sp=q=>{let bt=0,bd=Infinity;for(let k=0;k<=20000;k++){const d=G.dist(img(c,k/20000),q);if(d<bd){bd=d;bt=k/20000;}}return nearestOn(t=>img(c,t),q,0,1,bt);};
  const A=sp(fit(r.t0)),B=sp(fit(r.t1)),lo=Math.min(A.t,B.t),hi=Math.max(A.t,B.t);
  // exact -> fit
  let e1=0,e1t=0,tf=fa;const K=3000;
  for(let k=0;k<=K;k++){const t=lo+(hi-lo)*k/K,q=img(c,t);const n=nearestOn(fit,q,fa,fb,fa+(fb-fa)*(r.t0<r.t1?k/K:1-k/K));if(n.d>e1){e1=n.d;e1t=t;}}
  // fit -> exact (seeded by chord fraction)
  let e2=0,e2s=0;for(let k=0;k<=K;k++){const s=fa+(fb-fa)*k/K,q=fit(s),g=r.t0<r.t1?k/K:1-k/K;const n=nearestOn(t=>img(c,t),q,lo,hi,lo+(hi-lo)*g);if(n.d>e2){e2=n.d;e2s=s;}}
  // fit -> other fin's 3D image (cylinder), and the reverse
  const [oa,ob]=G.curveRange(oc);let e3=0,e3s=0;
  for(let k=0;k<=K;k++){const s=fa+(fb-fa)*k/K,q=fit(s);let bt=0,bd=Infinity;for(let j=0;j<=800;j++){const d=G.dist(G.curvePoint(oc,oa+(ob-oa)*j/800),q);if(d<bd){bd=d;bt=oa+(ob-oa)*j/800;}}
    const n=nearestOn(t=>G.curvePoint(oc,t),q,oa,ob,bt);if(n.d>e3){e3=n.d;e3s=s;}}
  let e4=0;for(let j=0;j<=K;j++){const q=G.curvePoint(oc,oa+(ob-oa)*j/K);let bs=fa,bd=Infinity;for(let k=0;k<=400;k++){const d=G.dist(fit(fa+(fb-fa)*k/400),q);if(d<bd){bd=d;bs=fa+(fb-fa)*k/400;}}e4=Math.max(e4,nearestOn(fit,q,fa,fb,bs).d);}
  console.log(lab,'reported error',r.error.toExponential(3),'| fit spans SP_CURVE t',lo.toFixed(9),'..',hi.toFixed(9),'(trim',e.curve.t0,'..',e.curve.t1+')',
    '| exact->fit max',e1.toExponential(3),'at t',e1t.toFixed(4),'| fit->exact max',e2.toExponential(3),'| fit->other fin max',e3.toExponential(3),'| other fin->fit max',e4.toExponential(3));
}
