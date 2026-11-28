// EXP-123 (NQ-077): the unseeded foot on a blend support at a spine point where the contact misses.
// Re-runs bsplineProject1's Gauss-Newton (same step, same clamp) from the grid's best point for up
// to 3,000 steps, printing the distance from the true foot (the spine's offset foot, exactly r
// away) every so often and the ratio between successive steps. Then the converter's own
// bsplineProject for comparison. usage: node gn.js <part> <face id> <spine t> <support 0|1>
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),F=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval'),fs=require('fs');
const [file,fid,ts,si]=process.argv.slice(2),M=N.build(S.readBrep(fs.readFileSync(file)).parsed),f=M.faces.find(x=>x.id===+fid),b=f.surface,x=v=>v.toExponential(3);
const c=b.spine.type==='trimmed'?b.spine.basis:b.spine,sp=F.spineOf(b,1e-8).curve,s=b.surfaces[+si],O=c.surfaces.find(o=>o.basis===s);
const p=G.curvePoint(sp,+ts),qo=G.surfaceInverse(O,p,{u:0.5,v:(O.basis.kv[O.basis.dv]+O.basis.kv[O.basis.ctrl[0].length])/2}),T=G.surfaceEval(s,qo.u,qo.v).p;
console.log(`true foot (${qo.u.toFixed(6)}, ${qo.v.toFixed(6)}), ${x(G.dist(T,p))} from the point`);
const nu=s.ctrl.length,nv=s.ctrl[0].length,u0=s.ku[s.du],u1=s.ku[nu],v0=s.kv[s.dv],v1=s.kv[nv];
let best={d:Infinity};const Gn=Math.max(24,nu*4),H=Math.max(24,nv*4);
for(let i=0;i<=Gn;i++)for(let j=0;j<=H;j++){const u=u0+(u1-u0)*i/Gn,v=v0+(v1-v0)*j/H,d=G.dist(p,G.bsplineSurface(s,u,v).p);if(d<best.d)best={u,v,d};}
console.log(`grid best (${best.u.toFixed(4)}, ${best.v.toFixed(4)}), ${x(best.d)} from the point, ${x(G.dist(G.bsplineSurface(s,best.u,best.v).p,T))} from the true foot`);
let u=best.u,v=best.v,prev=null;
for(let it=1;it<=3000;it++){const e=G.bsplineSurface(s,u,v),r=G.sub(p,e.p),lam=1e-12*(G.dot(e.du,e.du)+G.dot(e.dv,e.dv)),a=G.dot(e.du,e.du)+lam,bb=G.dot(e.du,e.dv),cc=G.dot(e.dv,e.dv)+lam,det=a*cc-bb*bb;
  const X=G.dot(r,e.du),Y=G.dot(r,e.dv),du=(cc*X-bb*Y)/det,dv=(a*Y-bb*X)/det;u=Math.min(u1,Math.max(u0,u+du));v=Math.min(v1,Math.max(v0,v+dv));
  const step=Math.hypot(du,dv);
  if([1,2,5,10,20,40,60,100,200,500,1000,2000,3000].includes(it))console.log(`step ${it}: (${u.toFixed(6)}, ${v.toFixed(6)}), ${x(G.dist(G.bsplineSurface(s,u,v).p,T))} from the true foot, step ${x(step)}${prev?', ratio '+(step/prev).toFixed(4):''}`);
  prev=step;if(step<1e-16)break;}
const q=G.bsplineProject(s,p);console.log(`converter's bsplineProject: (${q.u.toFixed(6)}, ${q.v.toFixed(6)}), ${x(G.dist(G.bsplineSurface(s,q.u,q.v).p,T))} from the true foot, distance ${x(q.d)}`);
// curvature across u at the true foot: normal turning rate over arc length
const nrm=(u,v)=>{const e=G.bsplineSurface(s,u,v);return G.unit(G.cross(e.du,e.dv));},h=1e-6,e=G.bsplineSurface(s,qo.u,qo.v);
for(const [name,dir] of [['u',[1,0]],['v',[0,1]]]){const n1=nrm(qo.u+h*dir[0],qo.v+h*dir[1]),n0=nrm(qo.u-h*dir[0],qo.v-h*dir[1]),len=G.norm(dir[0]?e.du:e.dv)*2*h;
  console.log(`radius of curvature along ${name} at the foot: ${(len/G.dist(n1,n0)*1e3).toFixed(4)} mm (the point is ${(G.dist(T,p)*1e3).toFixed(4)} mm off)`);}
