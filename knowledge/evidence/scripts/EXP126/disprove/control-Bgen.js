// Controls for spineBgen.js on each blend: chart points of the crease and the spine on the exact
// curves, and the contacts r from the spine.
const g=require('./geo'),X=require('./exact'),L=require('./load')();
for(const fid of process.argv.slice(2).map(Number)){
  const B=require('./spineBgen')(L,fid,{fresh:true});
  const seedK=P=>{const q=B.kpoly.reduce((a,q)=>g.dist(q.c,P)<g.dist(a.c,P)?q:a,B.kpoly[0]);const s0=B.K.solve(q.c,[1,0,0],q.x);return B.K.solve(q.c,B.K.tangent(s0),q.x);};
  const seedS=P=>{const q=B.spoly.reduce((a,q)=>g.dist(q.c,P)<g.dist(a.c,P)?q:a,B.spoly[0]);const s0=B.C.solve(q.c,[1,0,0],q.x);return B.C.solve(q.c,B.C.tangent(s0),q.x);};
  let mk=0,ms=0,mr=0;
  for(const P of B.b.surfaces[B.ic].spine.chart)mk=Math.max(mk,X.nearest(B.K,P,seedK(P),q=>q.c,q=>B.K.tangent(q)).d);
  for(const P of B.b.spine.chart){const n=X.nearest(B.C,P,seedS(P),q=>q.c,q=>B.C.tangent(q));ms=Math.max(ms,n.d);mr=Math.max(mr,Math.abs(g.dist(n.state.c,B.contactO(n.state))-B.r),Math.abs(g.dist(n.state.c,n.state.k)-B.r));}
  console.log('face',fid,'blend',B.b.node,'crease support',B.ic,'sA',B.sA,'s0',B.s0,'| crease chart -> exact crease max',mk.toExponential(2),'| spine chart -> exact spine max',ms.toExponential(2),'| contacts r off',mr.toExponential(2),'| points',B.kpoly.length,B.spoly.length);}
