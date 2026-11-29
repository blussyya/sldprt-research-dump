// Face 2664 at its near vertex (2017, 26 um from the T point): row errors at fine steps, and where
// the converter's own spine error (6.6e-8 m reported) sits: its fitted spine against its own
// corrector (fit.js corrector on the raw offsets), dense near t = 0 and over the whole spine.
const g=require('./geo'),X=require('./exact'),S=require('./spines'),L=require('./load')();
const Fit=require(L.R+'/src/brep/fit'),CG=require(L.R+'/src/geom/eval');
const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
const fid=2664,b=L.face(fid).surface,sp=b.spine,F=J.faces[fid].surface,C=S.twoOffsetsOf(sp,'ab');
const poly=S.polyline(C,sp.chart[0],sp.end.p,1e-6),Tp=sp.start.p;
const iA=b.surfaces.indexOf(C.A.b),contact=(st,i)=>i===iA?st.baseA:st.baseB;
const seedState=P=>poly.reduce((a,q)=>g.dist(q.c,P)<g.dist(a.c,P)?q:a,poly[0]);
for(const u of [0,0.002,0.004,0.006,0.0079,0.009,0.012,0.016,0.02,0.03,0.04,0.06]){const out=[];
  for(const v of [0,1]){const P=g.evalS(F,u,v,'poly').p,ns=X.nearest(C,P,seedState(P),q=>q.c,q=>C.tangent(q));
    const Q=[0,1].map(k=>contact(ns.state,k)),w=g.dist(P,Q[0])<=g.dist(P,Q[1])?0:1,nc=X.nearest(C,P,ns.state,q=>contact(q,w),null);
    out.push(`v=${v}: ${nc.d.toExponential(2)}`);}
  const P=g.evalS(F,u,0.5,'poly').p;console.log('u',u.toFixed(4),'dT',g.dist(X.nearest(C,P,seedState(P),q=>q.c,q=>C.tangent(q)).P,Tp).toExponential(3),out.join('  '));}
const c=J.faces[fid].spine,[S1,S2]=sp.surfaces;let worst={d:-1};
for(const t of [...Array(201).keys()].map(k=>k/200*0.01).concat([...Array(201).keys()].map(k=>k/200))){
  const e=g.curveDers(c,t);let Y;try{Y=Fit.corrector(S1,S2,e.p,g.unit(e.d),new Map());}catch(err){continue;}
  const d=g.dist(Y,e.p);if(d>worst.d)worst={d,t};}
console.log('converter fitted spine vs its own corrector: max',worst.d.toExponential(3),'at t',worst.t,'(arc length from T about',(worst.t*4.59e-3).toExponential(2),'m)');
