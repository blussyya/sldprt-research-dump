// Face 2664 near its far vertex (2018): where the spine leaves the supports' knot ranges, the
// fitted surface's sections (knots), and the row error profile at fine steps.
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=2664,b=L.face(fid).surface,sp=b.spine,F=J.faces[fid].surface,C=S.twoOffsetsOf(sp,'ab');
const poly=S.polyline(C,sp.chart[0],sp.end.p,1e-6),Tp=sp.start.p;
let prev=null;for(const q of poly){const k=(q.outA||'in')+'/'+(q.outB||'in');if(k!==prev)console.log('spine region',k,'from dT',g.dist(q.c,Tp).toExponential(4));prev=k;}
console.log('fitted u knots near the end:',F.ku.filter(k=>k>0.85).map(k=>k.toFixed(4)).join(' '));
const iA=b.surfaces.indexOf(C.A.b),contact=(st,i)=>i===iA?st.baseA:st.baseB;
const seedState=P=>poly.reduce((a,q)=>g.dist(q.c,P)<g.dist(a.c,P)?q:a,poly[0]);
for(let i=0;i<=40;i++){const u=0.90+0.08*i/40;const out=[];
  for(const v of [0,1]){const P=g.evalS(F,u,v,'poly').p,ns=X.nearest(C,P,seedState(P),q=>q.c,q=>C.tangent(q));
    const Q=[0,1].map(k=>contact(ns.state,k)),w=g.dist(P,Q[0])<=g.dist(P,Q[1])?0:1,nc=X.nearest(C,P,ns.state,q=>contact(q,w),null);
    out.push(`v=${v}: ${nc.d.toExponential(2)} dT=${g.dist(ns.P,Tp).toExponential(4)}`);}
  console.log('u',u.toFixed(4),out.join('  '));}
