// Claim 1, leftovers: the seeded plain feet on 15500 that still return null after ab2214a. Why?
// Re-runs the same Gauss-Newton (formulas copied from ab2214a's bsplineNewton) and reports, per case,
// |p - S| at the end, the smallest unclamped 3D step seen in 30 iterations, and the last step.
const evalx=require('./evalx');const SP=require('path').join(__dirname,'data');
const rec=JSON.parse(require('fs').readFileSync(SP+'/c1_new.json','utf8')).rec;const Gn=evalx('conv-ab2214a');
const {load,FACE}=require('./lib');const {M}=load(FACE,'conv-ab2214a');
let sp=M.faces.find(f=>f.id===13093).surface.spine;if(sp.type==='trimmed')sp=sp.basis;
let sp2=sp.surfaces.find(s=>s.type==='blend').spine;if(sp2.type==='trimmed')sp2=sp2.basis;const S=sp2.surfaces.find(s=>s.type==='bspline');
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];const u0=S.ku[S.du],u1=S.ku[S.ctrl.length],v0=S.kv[S.dv],v1=S.kv[S.ctrl[0].length];
const cases=rec.filter(c=>!Gn.bsplineNewton(S,c.p,c.near.u,c.near.v));const hist={};let shown=0;
for(const c of cases){let u=c.near.u,v=c.near.v,minStep=Infinity,last,dp,clampHits=0;
  for(let it=0;it<30;it++){const e=Gn.bsplineSurface(S,u,v),r=[0,1,2].map(k=>c.p[k]-e.p[k]),a=dot(e.du,e.du),b=dot(e.du,e.dv),cc=dot(e.dv,e.dv),det=a*cc-b*b,x=dot(r,e.du),y=dot(r,e.dv),su=(cc*x-b*y)/det,sv=(a*y-b*x)/det;
    last=Math.hypot(...[0,1,2].map(k=>e.du[k]*su+e.dv[k]*sv));minStep=Math.min(minStep,last);dp=Math.hypot(...r);
    const nu=Math.min(u1,Math.max(u0,u+su)),nv=Math.min(v1,Math.max(v0,v+sv));if(nu!==u+su||nv!==v+sv)clampHits++;u=nu;v=nv;}
  const key=(clampHits?'clamped at a knot edge':'inside')+', min step '+(minStep<1e-14?'<1e-14':minStep<1e-12?'1e-14..1e-12':'>1e-12');hist[key]=(hist[key]||0)+1;
  if(shown<4){shown++;console.log('case u',u.toExponential(3),'v',v.toFixed(4),'|p-S|',dp.toExponential(2),'min step',minStep.toExponential(2),'last step',last.toExponential(2),'clamp hits',clampHits);}}
console.log('still null after ab2214a:',cases.length,JSON.stringify(hist));
