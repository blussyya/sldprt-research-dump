// Claim 1: time the spine fits behind blend 15483 under one converter copy, count feet on B-surface 15500,
// save the fitted spines for a cross-version comparison. usage: node c1a_spine_time.js <conv dir> <out.json>
const {load,FACE}=require('./lib');
const conv=process.argv[2],out=process.argv[3];
const {M,G,Fit}=load(FACE,conv);
const B=M.faces.find(f=>f.id===13093).surface;          // blend 15483
let sp=B.spine;if(sp.type==='trimmed')sp=sp.basis;
const B480=sp.surfaces.find(s=>s.type==='blend');       // blend 15480, a spine surface of 15483
let sp2=B480.spine;if(sp2.type==='trimmed')sp2=sp2.basis;
const S500=sp2.surfaces.find(s=>s.type==='bspline');    // B-surface 15500
console.log('blend',B.node,'spine surf blend',B480.node,'its spine',sp2.node,'bspline',S500.node,S500.ctrl.length+'x'+S500.ctrl[0].length);
// |dS/du|, |dS/dv| on 15500
let mu=Infinity,Mu=0,mv=Infinity,Mv=0;for(let i=0;i<=10;i++)for(let j=0;j<=10;j++){const u=S500.ku[S500.du]+(S500.ku[S500.ctrl.length]-S500.ku[S500.du])*i/10,v=S500.kv[S500.dv]+(S500.kv[S500.ctrl[0].length]-S500.kv[S500.dv])*j/10,e=G.surfaceEval(S500,u,v);
  const a=G.norm(e.du),b=G.norm(e.dv);mu=Math.min(mu,a);Mu=Math.max(Mu,a);mv=Math.min(mv,b);Mv=Math.max(Mv,b);}
console.log('|Su| m/unit',mu.toExponential(2),'..',Mu.toExponential(2),' |Sv|',mv.toExponential(2),'..',Mv.toExponential(2));
// count and time surfaceInverse calls (from fit.js footOn) by surface
const orig=G.surfaceInverse,stats=new Map(),rec=[];
G.surfaceInverse=function(s,p,near){const t=process.hrtime.bigint();const r=orig(s,p,near);const dt=Number(process.hrtime.bigint()-t)/1e6;
  const k=s.type+s.node+(s.type==='offset'?'('+s.basis.type+s.basis.node+')':'');const st=stats.get(k)||{n:0,ms:0,seeded:0};st.n++;st.ms+=dt;if(near)st.seeded++;stats.set(k,st);
  if(s===S500&&near&&rec.length<4000)rec.push({p,near,r});return r;};
let t=Date.now();const A=Fit.spineOf(B480,1e-10);const tA=Date.now()-t;
t=Date.now();const C=Fit.spineOf(B,1e-8);const tC=Date.now()-t;
console.log('spineOf(15480) ms',tA,'error',A.error,'ctrl',A.curve.ctrl.length);
console.log('spineOf(15483) ms',tC,'error',C.error,'ctrl',C.curve.ctrl.length);
for(const [k,v] of [...stats].sort((a,b)=>b[1].ms-a[1].ms).slice(0,8))console.log('  feet on',k,'calls',v.n,'seeded',v.seeded,'ms',v.ms.toFixed(0));
require('fs').writeFileSync(out,JSON.stringify({conv,tA,tC,A:A.curve,C:C.curve,rec}));
