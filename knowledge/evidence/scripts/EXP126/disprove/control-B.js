// Controls for the blend 15483 references: Parasolid's chart points of the crease (16795) and of the
// spine (16794) must lie on them; the spine's contacts must be 2 mm from it; edge 11196's own
// SP_CURVE on offset15507 (Parasolid's, within the edge tolerance 3.5e-6 m) must lie near contact 0.
const g=require('./geo'),X=require('./exact'),L=require('./load')();
const t=Date.now();const B=require('./spineB')(L,{fresh:true});
console.log('sA',B.sA,'s0',B.s0,'crease points',B.kpoly.length,'spine points',B.spoly.length,'built in',(Date.now()-t)/1000,'s');
const sk=p=>B.kpoly.reduce((a,q)=>g.dist(q.c,p)<g.dist(a.c,p)?q:a,B.kpoly[0]);
const ss=p=>B.spoly.reduce((a,q)=>g.dist(q.c,p)<g.dist(a.c,p)?q:a,B.spoly[0]);
const kstate=q=>{const s=B.K.solve(q.c,g.unit(g.sub(q.c,q.c.map((z,i)=>z+1))),q.x);return s;};
const cr=B.b.surfaces[1].spine,sp=B.b.spine;
for(const [i,P] of cr.chart.entries()){const q=sk(P);const s0=B.K.solve(q.c,[1,0,0],q.x);const s1=B.K.solve(q.c,B.K.tangent(s0),q.x);const n=X.nearest(B.K,P,s1,q2=>q2.c,q2=>B.K.tangent(q2));console.log(' crease chart',i,'to exact crease',n.d.toExponential(2));}
for(const [i,P] of sp.chart.entries()){const q=ss(P);const s0=B.C.solve(q.c,[1,0,0],q.x);const s1=B.C.solve(q.c,B.C.tangent(s0),q.x);const n=X.nearest(B.C,P,s1,q2=>q2.c,q2=>B.C.tangent(q2));
  console.log(' spine chart',i,'to exact spine',n.d.toExponential(2),'res',n.res.toExponential(1),'|c - k| - r',(g.dist(n.state.c,n.state.k)-0.002).toExponential(1),'|c - contact0| - r',(g.dist(n.state.c,B.contact0(n.state))-0.002).toExponential(1),'region A',n.state.outA||'in');}
// edge 11196's fin on offset15507
const e=L.N.edges.get(11196),pc=e.pcurves.find(p=>p.face===13157).curve,CG=require(L.R+'/src/geom/eval');
let worst=0;const k=pc.type==='trimmed'?pc.basis:pc;const [a,z]=CG.curveRange(k);
for(let i=0;i<=40;i++){const P=CG.curvePoint(k,a+(z-a)*i/40),q=ss(P);const s1=B.C.solve(q.c,B.C.tangent(B.C.solve(q.c,[1,0,0],q.x)),q.x);
  const n=X.nearest(B.C,P,s1,B.contact0,null);worst=Math.max(worst,n.d);}
console.log(' edge 11196 fin on offset15507 (whole 2D curve) to exact contact 0: max',worst.toExponential(3),'(edge tolerance',e.tolerance+')');
