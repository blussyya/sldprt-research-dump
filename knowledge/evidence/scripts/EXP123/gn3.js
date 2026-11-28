// EXP-123 (NQ-077): three versions of the plain Gauss-Newton foot from the grid's best point:
// as is; with a step that moves away replaced by the parabola minimum along it; and with such a step
// replaced by a Newton step with the curvature term (differenced exact first derivatives, as the
// converter's free feet do), falling back to the parabola if that Hessian isn't positive. Distance of
// each result from the exact foot: the spine point's foot on its own offset, which lies exactly r away.
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const [file,fid,list,si]=process.argv.slice(2),M=N.build(S.readBrep(fs.readFileSync(file)).parsed),f=M.faces.find(x=>x.id===+fid),b=f.surface,x=v=>v.toExponential(2);
const c=b.spine.type==='trimmed'?b.spine.basis:b.spine,sp=F.spineOf(b,1e-8).curve,s=b.surfaces[+si],O=c.surfaces.find(o=>o.basis===s);
const nu=s.ctrl.length,nv=s.ctrl[0].length,u0=s.ku[s.du],u1=s.ku[nu],v0=s.kv[s.dv],v1=s.kv[nv],cl=(a,b,z)=>Math.min(b,Math.max(a,z)),hu=1e-6*(u1-u0),hv=1e-6*(v1-v0);
function run(p,u,v,mode){let e=G.bsplineSurface(s,u,v),it=0,fixed=0;
  for(;it<60;it++){const r=G.sub(p,e.p),lam=1e-12*(G.dot(e.du,e.du)+G.dot(e.dv,e.dv)),a=G.dot(e.du,e.du)+lam,bb=G.dot(e.du,e.dv),cc=G.dot(e.dv,e.dv)+lam,det=a*cc-bb*bb;
    const X=G.dot(r,e.du),Y=G.dot(r,e.dv),du=(cc*X-bb*Y)/det,dv=(a*Y-bb*X)/det;let nu2=cl(u0,u1,u+du),nv2=cl(v0,v1,v+dv);
    if(Math.abs(du)<1e-16&&Math.abs(dv)<1e-16)break;
    let e2=G.bsplineSurface(s,nu2,nv2);const f0=G.dot(r,r),r2=G.sub(p,e2.p),f1=G.dot(r2,r2);
    if(mode&&f1>f0){fixed++;let done=false;
      if(mode==='newton'){const U1=G.bsplineSurface(s,u+hu,v),U0=G.bsplineSurface(s,u-hu,v),V1=G.bsplineSurface(s,u,v+hv),V0=G.bsplineSurface(s,u,v-hv);
        const ruu=G.dot(r,G.sub(U1.du,U0.du))/(2*hu),rvv=G.dot(r,G.sub(V1.dv,V0.dv))/(2*hv),ruv=(G.dot(r,G.sub(U1.dv,U0.dv))/(2*hu)+G.dot(r,G.sub(V1.du,V0.du))/(2*hv))/2;
        const A=a-ruu,B=bb-ruv,C=cc-rvv,D=A*C-B*B;
        if(A>0&&D>0){const su=(C*X-B*Y)/D,sv=(A*Y-B*X)/D,n3=cl(u0,u1,u+su),m3=cl(v0,v1,v+sv),e3=G.bsplineSurface(s,n3,m3),r3=G.sub(p,e3.p);
          if(G.dot(r3,r3)<f0){nu2=n3;nv2=m3;e2=e3;done=true;}}}
      if(!done){const tu=nu2-u,tv=nv2-v,g=-2*(X*tu+Y*tv),h=f1-f0-g,al=Math.min(1,Math.max(0.01,h>0?-g/(2*h):0.5));nu2=u+al*tu;nv2=v+al*tv;e2=G.bsplineSurface(s,nu2,nv2);}}
    u=nu2;v=nv2;e=e2;}
  return {u,v,p:e.p,it,fixed};}
for(const t of list.split(',').map(Number)){const p=G.curvePoint(sp,t);let best={d:Infinity};
  const Gn=Math.max(24,nu*4),H=Math.max(24,nv*4);for(let i=0;i<=Gn;i++)for(let j=0;j<=H;j++){const u=u0+(u1-u0)*i/Gn,v=v0+(v1-v0)*j/H,d=G.dist(p,G.bsplineSurface(s,u,v).p);if(d<best.d)best={u,v,d};}
  const q=G.surfaceInverse(O,p,{u:best.u,v:best.v}),T=G.surfaceEval(s,q.u,q.v).p,ref=G.dist(G.surfaceEval(O,q.u,q.v).p,p);
  const out=[null,'parabola','newton'].map(m=>{const r=run(p,best.u,best.v,m);return `${m||'plain'} ${x(G.dist(r.p,T))} in ${r.it}${m?` (${r.fixed} replaced)`:''}`;});
  console.log(`t ${t} (reference foot ${x(ref)} off the offset): ${out.join('; ')}`);}
