// Second pass on a fitted blend on two B-surface supports, over the face's own spine range:
//  (1) fitted -> exact pipe, radial, on a dense grid restricted to the face
//  (2) boundary rows v=0,1 -> the exact contact curve, true nearest point on the curve (not the
//      point at the same station), signed: + beyond the contact (outside the arc), - short of it
//  (3) exact contact points -> the fitted surface (foot clamped to the surface's [0,1]^2): the
//      gap an exact contact edge would have to the surface
//   node measure-face-A2.js <fit.json> <faceId> [nu] [nv]
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=+process.argv[3],NU=+(process.argv[4]||600),NV=+(process.argv[5]||12);
const b=L.face(fid).surface,sp=b.spine,fit=J.faces[fid],F=fit.surface,r=Math.abs(b.range[0]);
const C=S.twoOffsetsOf(sp,'ab'),poly=S.polyline(C,sp.chart[0],sp.end.p,1e-5),Tp=sp.start.p;
const iA=b.surfaces.indexOf(C.A.b);const contact=(st,i)=>i===iA?st.baseA:st.baseB;
const seedState=P=>{let bi=0,bd=Infinity;poly.forEach((q,k)=>{const d=g.dist(q.c,P);if(d<bd){bd=d;bi=k;}});return poly[bi];};
const nearSpine=P=>X.nearest(C,P,seedState(P),q=>q.c,q=>C.tangent(q));
// face extent along the spine: the stations of its vertices, as distances from T
const f=L.face(fid),vs=[...new Set(f.loops.flatMap(l=>l.coedges.flatMap(co=>L.N.edges.get(co.edge).v)))];
const vst=vs.map(v=>({v,dT:g.dist(nearSpine(L.N.vertices.get(v).p).P,Tp)}));
const lo=Math.min(...vst.map(x=>x.dT)),hi=Math.max(...vst.map(x=>x.dT));
console.log('face',fid,'reported',fit.error,'| vertex stations (m from T):',vst.map(x=>x.v+':'+x.dT.toExponential(4)).join(' '));
// the fitted surface's u of a station: bisection on dT of the v=0.5 curve
const dTu=u=>g.dist(nearSpine(g.evalS(F,u,0.5,'poly').p).P,Tp);
const uOf=d=>{let a=0,z=1;for(let k=0;k<40;k++){const m=(a+z)/2;if(dTu(m)<d)a=m;else z=m;}return (a+z)/2;};
const ua=uOf(lo),uz=uOf(hi);console.log(' face spans fitted u',ua.toFixed(6),'..',uz.toFixed(6));
// (1) radial
let rad={d:-1};
for(let i=0;i<=NU;i++)for(let j=0;j<=NV;j++){const u=ua+(uz-ua)*i/NU,v=j/NV,P=g.evalS(F,u,v,'poly').p,n=nearSpine(P),e=Math.abs(g.dist(P,n.P)-r);if(e>rad.d)rad={d:e,u,v};}
console.log(' (1) radial: max',rad.d.toExponential(3),'at u',rad.u.toFixed(5),'v',rad.v.toFixed(3),'(',(NU+1)*(NV+1),'points)');
// (2) rows
for(const vrow of [0,1]){let worst={d:-1},over=0,n=0;const prof=[];
  for(let i=0;i<=NU*2;i++){const u=ua+(uz-ua)*i/(NU*2),P=g.evalS(F,u,vrow,'poly').p,ns=nearSpine(P);
    const P0=contact(ns.state,0),P1=contact(ns.state,1),which=g.dist(P,P0)<=g.dist(P,P1)?0:1;
    const nc=X.nearest(C,P,ns.state,q=>contact(q,which),null);
    // sign: beyond the contact when the angle from the other contact exceeds the arc
    const c=ns.P,a0=g.unit(g.sub(P0,c)),a1=g.unit(g.sub(P1,c)),w=g.unit(g.sub(P,c)),Th=Math.acos(Math.min(1,g.dot(a0,a1))),tOther=Math.acos(Math.min(1,g.dot(which?a0:a1,w)));
    const sgn=tOther>Th?1:-1;n++;if(nc.d>1e-8)over++;
    if(nc.d>worst.d)worst={d:nc.d,u,sgn,dT:g.dist(c,Tp),Th,which};
    if(i%(NU/10)===0)prof.push(`u=${u.toFixed(4)} dT=${g.dist(c,Tp).toExponential(3)} arc=${Th.toExponential(2)} d=${(sgn*nc.d).toExponential(2)}`);}
  console.log(' (2) row v='+vrow+' -> exact contact',worst.which,': max',worst.d.toExponential(3),worst.sgn>0?'(beyond the contact)':'(short of the contact)','at u',worst.u.toFixed(5),'dT',worst.dT.toExponential(4),'arc angle',worst.Th.toExponential(2),'| over 1e-8:',over,'of',n);
  console.log('     '+prof.join('\n     '));}
// (3) exact contacts -> fitted surface
function footF(P,u,v){for(let it=0;it<60;it++){const e=g.evalS(F,u,v,'poly'),w=g.sub(e.p,P),a=g.dot(e.su,e.su),bb=g.dot(e.su,e.sv),c=g.dot(e.sv,e.sv),x=g.dot(w,e.su),y=g.dot(w,e.sv),D=a*c-bb*bb;
  const nu=Math.min(1,Math.max(0,u-(c*x-bb*y)/D)),nv=Math.min(1,Math.max(0,v-(a*y-bb*x)/D));if(Math.abs(nu-u)<1e-15&&Math.abs(nv-v)<1e-15)break;u=nu;v=nv;}
  return {u,v,d:g.dist(g.evalS(F,u,v,'poly').p,P)};}
for(const i of [0,1]){let worst={d:-1},over=0,n=0;
  for(let k=0;k<=NU*2;k++){const u=ua+(uz-ua)*k/(NU*2),P=g.evalS(F,u,0.5,'poly').p,ns=nearSpine(P),E=contact(ns.state,i);
    // seed v at the row nearer E
    const f0=footF(E,u,0),f1=footF(E,u,1),ft=f0.d<f1.d?f0:f1;n++;if(ft.d>1e-8)over++;if(ft.d>worst.d)worst={d:ft.d,u:ft.u,v:ft.v,dT:g.dist(ns.P,Tp)};}
  console.log(' (3) exact contact',i,'-> fitted surface: max',worst.d.toExponential(3),'at fitted u',worst.u.toFixed(5),'v',worst.v.toFixed(4),'dT',worst.dT.toExponential(4),'| over 1e-8:',over,'of',n);}
