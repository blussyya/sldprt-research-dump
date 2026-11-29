// Generic version (any crease blend face, spineBgen.js). Fitted blend 15483 surface of face 13171 or 13093 against the exact rolling-ball surface (pipe of
// 2 mm round the exact spine between contact 0 on offset15507 and the crease):
//  (1) radial, fitted -> exact, over the face's spine range
//  (2) boundary rows v=0,1 -> exact contact curve (true nearest point), signed (+ beyond, - short)
//  (3) exact contacts -> fitted surface (foot clamped to [0,1]^2)
//   node measure-face-B.js <fit.json> <faceId> [nu] [nv]
const g=require('./geo'),X=require('./exact'),L=require('./load')();
const B=require('./spineBgen')(L,+process.argv[3]);
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=+process.argv[3],NU=+(process.argv[4]||400),NV=+(process.argv[5]||8);
const fit=J.faces[fid],F=fit.surface,r=B.r,C=B.C;
const seeds=B.spoly.map(q=>{const s0=C.solve(q.c,[1,0,0],q.x);return C.solve(q.c,C.tangent(s0),q.x);});
const arc=[0];for(let i=1;i<seeds.length;i++)arc.push(arc[i-1]+g.dist(seeds[i].c,seeds[i-1].c));
const seedIdx=P=>{let bi=0,bd=Infinity;seeds.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});return bi;};
const nearSpine=P=>{const k=seedIdx(P);const n=X.nearest(C,P,seeds[k],q=>q.c,q=>C.tangent(q));n.k=k;return n;};
// station: arc length of the nearest polyline point plus the offset along its tangent
const station=n=>arc[n.k]+g.dot(g.sub(n.P,seeds[n.k].c),C.tangent(seeds[n.k]));
const ctc=B.contacts;
const f=L.face(fid),vs=[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(co=>L.N.edges.get(co.edge).v)))];
// vertices off the blend (on the crease or contact 0 ends) are 2 mm from the spine; take their stations
const vst=vs.map(v=>station(nearSpine(L.N.vertices.get(v).p)));const lo=Math.min(...vst),hi=Math.max(...vst);
console.log('face',fid,'reported',fit.error,'| face spine stations',lo.toExponential(4),'..',hi.toExponential(4),'m (spine length',arc[arc.length-1].toExponential(4)+')');
const stU=u=>station(nearSpine(g.evalS(F,u,0.5,'poly').p));
const uOf=s=>{let a=0,z=1;for(let k=0;k<45;k++){const m=(a+z)/2;if(stU(m)<s)a=m;else z=m;}return (a+z)/2;};
let ua=uOf(lo),uz=uOf(hi);if(ua>uz)[ua,uz]=[uz,ua];console.log(' face spans fitted u',ua.toFixed(6),'..',uz.toFixed(6));
let rad={d:-1};
for(let i=0;i<=NU;i++)for(let j=0;j<=NV;j++){const u=ua+(uz-ua)*i/NU,v=j/NV,P=g.evalS(F,u,v,'poly').p,n=nearSpine(P),e=Math.abs(g.dist(P,n.P)-r);if(e>rad.d)rad={d:e,u,v};}
console.log(' (1) radial: max',rad.d.toExponential(3),'at u',rad.u.toFixed(5),'v',rad.v.toFixed(3),'(',(NU+1)*(NV+1),'points)');
for(const vrow of [0,1]){let worst={d:-1},over=0,n=0;
  for(let i=0;i<=NU*2;i++){const u=ua+(uz-ua)*i/(NU*2),P=g.evalS(F,u,vrow,'poly').p,ns=nearSpine(P);
    const Q=ctc.map(fn=>fn(ns.state)),which=g.dist(P,Q[0])<=g.dist(P,Q[1])?0:1;
    const nc=X.nearest(C,P,ns.state,ctc[which],null);
    const c=ns.P,a0=g.unit(g.sub(Q[0],c)),a1=g.unit(g.sub(Q[1],c)),w=g.unit(g.sub(P,c)),Th=Math.acos(Math.min(1,g.dot(a0,a1))),tOther=Math.acos(Math.min(1,g.dot(which?a0:a1,w)));
    const sgn=tOther>Th?1:-1;n++;if(nc.d>1e-8)over++;if(nc.d>worst.d)worst={d:nc.d,u,sgn,which,s:station(ns)};}
  console.log(' (2) row v='+vrow+' -> exact contact',worst.which,': max',worst.d.toExponential(3),worst.sgn>0?'(beyond)':'(short)','at u',worst.u.toFixed(5),'station',worst.s.toExponential(4),'| over 1e-8:',over,'of',n);}
function footF(P,u,v){for(let it=0;it<60;it++){const e=g.evalS(F,u,v,'poly'),w=g.sub(e.p,P),a=g.dot(e.su,e.su),bb=g.dot(e.su,e.sv),c=g.dot(e.sv,e.sv),x=g.dot(w,e.su),y=g.dot(w,e.sv),D=a*c-bb*bb;
  const nu=Math.min(1,Math.max(0,u-(c*x-bb*y)/D)),nv=Math.min(1,Math.max(0,v-(a*y-bb*x)/D));if(Math.abs(nu-u)<1e-15&&Math.abs(nv-v)<1e-15)break;u=nu;v=nv;}
  return {u,v,d:g.dist(g.evalS(F,u,v,'poly').p,P)};}
for(const i of [0,1]){let worst={d:-1},over=0,n=0;
  for(let k=0;k<=NU*2;k++){const u=ua+(uz-ua)*k/(NU*2),P=g.evalS(F,u,0.5,'poly').p,ns=nearSpine(P),E=ctc[i](ns.state);
    const f0=footF(E,u,0),f1=footF(E,u,1),ft=f0.d<f1.d?f0:f1;n++;if(ft.d>1e-8)over++;if(ft.d>worst.d)worst={d:ft.d,u:ft.u,v:ft.v,s:station(ns)};}
  console.log(' (3) exact contact',i,'-> fitted surface: max',worst.d.toExponential(3),'at fitted u',worst.u.toFixed(5),'v',worst.v.toFixed(4),'station',worst.s.toExponential(4),'| over 1e-8:',over,'of',n);}
