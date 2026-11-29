// How far a fitted edge is from the fitted surface of the blend face it bounds (same tree's fits):
// the gap the STEP face would have between its edge and its surface. Foot clamped to [0,1]^2.
//   node edge-on-surface.js <fit.json> <edgeId> <blendFaceId> [samples]
const g=require('./geo');
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const eid=+process.argv[3],fid=+process.argv[4],M=+(process.argv[5]||1000);
const F=J.faces[fid].surface,e=J.edges[eid],c=e.curve;
function footF(P,u,v){for(let it=0;it<80;it++){const s=g.evalS(F,u,v,'poly'),w=g.sub(s.p,P),a=g.dot(s.su,s.su),bb=g.dot(s.su,s.sv),cc=g.dot(s.sv,s.sv),x=g.dot(w,s.su),y=g.dot(w,s.sv),D=a*cc-bb*bb;
  const nu=Math.min(1,Math.max(0,u-(cc*x-bb*y)/D)),nv=Math.min(1,Math.max(0,v-(a*y-bb*x)/D));if(Math.abs(nu-u)<1e-15&&Math.abs(nv-v)<1e-15)break;u=nu;v=nv;}
  return {u,v,d:g.dist(g.evalS(F,u,v,'poly').p,P)};}
// seed: a coarse grid of the surface
const grid=[];for(let i=0;i<=400;i++)for(const v of [0,0.25,0.5,0.75,1])grid.push({u:i/400,v,p:g.evalS(F,i/400,v,'poly').p});
let worst={d:-1},over=0,prev=null;const prof=[];
for(let i=0;i<=M;i++){const P=g.curveDers(c,e.t0+(e.t1-e.t0)*i/M).p;let s=prev;
  if(!s){s=grid.reduce((a,q)=>g.dist(q.p,P)<g.dist(a.p,P)?q:a,grid[0]);}
  const f=footF(P,s.u,s.v);prev=f;if(f.d>1e-8)over++;if(f.d>worst.d)worst={d:f.d,i,u:f.u,v:f.v};if(f.d>1e-8||i%100===0)prof.push(i+":"+f.u.toFixed(4)+":"+f.d.toExponential(1));}console.log(prof.join(" "));
console.log(process.argv[2].split('/').pop(),'edge',eid,'-> fitted surface of face',fid,': max',worst.d.toExponential(3),'at sample',worst.i,'(u',worst.u.toFixed(5),'v',worst.v.toFixed(4)+') | over 1e-8:',over,'of',M+1);
