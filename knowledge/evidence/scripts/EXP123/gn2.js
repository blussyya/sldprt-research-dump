// EXP-123 (NQ-077): bsplineProject1's Gauss-Newton with one change: a step that moves the foot further
// from p is replaced by the minimum of the parabola through f(0), f'(0) and f(1) along it
// (f = |p - S|^2). Steps that get nearer are unchanged. From the grid's best point, at spine points
// of a blend face, on one support. Reports the steps taken and the final distance.
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const [file,fid,list,si]=process.argv.slice(2),M=N.build(S.readBrep(fs.readFileSync(file)).parsed),f=M.faces.find(x=>x.id===+fid),b=f.surface,x=v=>v.toExponential(3);
const sp=F.spineOf(b,1e-8).curve,s=b.surfaces[+si],nu=s.ctrl.length,nv=s.ctrl[0].length,u0=s.ku[s.du],u1=s.ku[nu],v0=s.kv[s.dv],v1=s.kv[nv],cl=(a,b,z)=>Math.min(b,Math.max(a,z));
function run(p,u,v,guard){let e=G.bsplineSurface(s,u,v),it=0,damped=0;
  for(;it<60;it++){const r=G.sub(p,e.p),lam=1e-12*(G.dot(e.du,e.du)+G.dot(e.dv,e.dv)),a=G.dot(e.du,e.du)+lam,bb=G.dot(e.du,e.dv),cc=G.dot(e.dv,e.dv)+lam,det=a*cc-bb*bb;
    const X=G.dot(r,e.du),Y=G.dot(r,e.dv),du=(cc*X-bb*Y)/det,dv=(a*Y-bb*X)/det;let nu2=cl(u0,u1,u+du),nv2=cl(v0,v1,v+dv);
    if(Math.abs(du)<1e-16&&Math.abs(dv)<1e-16)break;
    let e2=G.bsplineSurface(s,nu2,nv2);
    if(guard){const f0=G.dot(r,r),r2=G.sub(p,e2.p),f1=G.dot(r2,r2);
      if(f1>f0){const tu=nu2-u,tv=nv2-v,g=-2*(X*tu+Y*tv),h=f1-f0-g,al=h>0?-g/(2*h):0.5;nu2=u+Math.min(1,Math.max(0.01,al))*tu;nv2=v+Math.min(1,Math.max(0.01,al))*tv;e2=G.bsplineSurface(s,nu2,nv2);damped++;}}
    u=nu2;v=nv2;e=e2;}
  return {u,v,d:G.dist(e.p,p),it,damped};}
for(const t of list.split(',').map(Number)){const p=G.curvePoint(sp,t);let best={d:Infinity};
  const Gn=Math.max(24,nu*4),H=Math.max(24,nv*4);for(let i=0;i<=Gn;i++)for(let j=0;j<=H;j++){const u=u0+(u1-u0)*i/Gn,v=v0+(v1-v0)*j/H,d=G.dist(p,G.bsplineSurface(s,u,v).p);if(d<best.d)best={u,v,d};}
  const a=run(p,best.u,best.v,false),g=run(p,best.u,best.v,true);
  console.log(`t ${t}: grid ${x(best.d)}; plain -> (${a.u.toFixed(6)}, ${a.v.toFixed(6)}) ${x(a.d)} in ${a.it} steps; guarded -> (${g.u.toFixed(6)}, ${g.v.toFixed(6)}) ${x(g.d)} in ${g.it} steps, ${g.damped} damped`);}
