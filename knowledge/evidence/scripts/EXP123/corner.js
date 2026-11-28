// EXP-123: Parasolid's chart points of face 13194's spine that lie outside offset B's basis in both u
// and v (a corner of its extension). Distance from each to the offset built on two corner
// extensions of the basis: the converter's (S + Su a + Sv b, tangents Su and Sv), and the same with
// the cross-derivative kept (S + Su a + Sv b + Suv a b, tangents Su + Suv b and Sv + Suv a), which is
// what each of the edge extensions already does. Suv comes from the converter's own v extension at
// the corner, whose du is Su + Suv b. Control: chart points inside or on an edge of the range.
const R=process.env.CONV||'/home/user/solidworks-converters',S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),fs=require('fs');
const M=N.build(S.readBrep(fs.readFileSync(process.argv[2])).parsed),f=M.faces.find(x=>x.id===+process.argv[3]),b=f.surface;
const c=b.spine.type==='trimmed'?b.spine.basis:b.spine,O=c.surfaces[+(process.argv[4]||1)],B=O.basis,D=B.sense===-1?-O.d:O.d;
const u0=B.ku[B.du],u1=B.ku[B.ctrl.length],v0=B.kv[B.dv],v1=B.kv[B.ctrl[0].length],x=v=>v.toExponential(3);
function ext(u,v,twist){const uc=Math.min(u1,Math.max(u0,u)),vc=Math.min(v1,Math.max(v0,v)),a=u-uc,bb=v-vc;
  if(!a||!bb||!twist){const e=G.bsplineSurface(B,u,v);return e;}
  const e=G.bsplineSurface(B,uc,vc),h=1e-3*(v1-v0)*(vc===v0?-1:1),Suv=G.mul(G.sub(G.bsplineSurface(B,uc,vc+h).du,e.du),1/h);
  return {p:G.add(e.p,G.add(G.mul(e.du,a),G.add(G.mul(e.dv,bb),G.mul(Suv,a*bb)))),du:G.add(e.du,G.mul(Suv,bb)),dv:G.add(e.dv,G.mul(Suv,a))};}
const off=(u,v,tw)=>{const e=ext(u,v,tw);return G.add(e.p,G.mul(G.unit(G.cross(e.du,e.dv)),D));};
function foot(q,u,v,tw){for(let it=0;it<60;it++){const h=1e-7,p=off(u,v,tw),pu=G.mul(G.sub(off(u+h,v,tw),off(u-h,v,tw)),1/(2*h)),pv=G.mul(G.sub(off(u,v+h,tw),off(u,v-h,tw)),1/(2*h)),r=G.sub(q,p);
  const a=G.dot(pu,pu),bq=G.dot(pu,pv),cq=G.dot(pv,pv),g1=G.dot(pu,r),g2=G.dot(pv,r),det=a*cq-bq*bq;if(!det)break;
  const du=(cq*g1-bq*g2)/det,dv=(a*g2-bq*g1)/det;u+=du;v+=dv;if(Math.hypot(du,dv)<1e-15)break;}
  return {u,v,d:G.dist(off(u,v,tw),q)};}
// check the twist-free path reproduces the converter's offset
console.log(`check: converter offset against ext(no twist) at (-0.5, v0-0.001): ${x(G.dist(G.surfaceEval(O,-0.5,v0-0.001).p,off(-0.5,v0-0.001,false)))}`);
console.log(`basis u ${u0}..${u1}, v ${v0}..${v1}`);
let near={u:0.5,v:(v0+v1)/2};
c.chart.forEach((q,i)=>{const r0=G.surfaceInverse(O,q,near),a=foot(q,r0.u,r0.v,false),t=foot(q,r0.u,r0.v,true);near={u:a.u,v:a.v};
  const where=(a.u<u0||a.u>u1?'u out':'u in')+', '+(a.v<v0||a.v>v1?'v out':'v in');
  console.log(`chart ${i} (${where}, u ${a.u.toFixed(4)}, v ${a.v.toFixed(6)}): converter's extension ${x(a.d)}, with the cross-derivative ${x(t.d)}`);});
