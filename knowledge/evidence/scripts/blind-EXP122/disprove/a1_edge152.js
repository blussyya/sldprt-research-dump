// Part A, edge 152: what the edge, its curve, trim and fins are, where each end's projection and
// trim parameter land, and what the converter's fit reports (main and the seeded copy).
// node a1_edge152.js [conv-root]
const R=process.argv[2]||'/home/user/solidworks-converters';
const S=require(R+'/src'),N=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),F=require(R+'/src/brep/fit'),fs=require('fs');
const file='/home/user/sldprt-research-dump/test files online/2025/f0b9a118_Standoff_M3x0.5_37 mm_Male to Female.SLDPRT';
const M=N.build(S.readBrep(fs.readFileSync(file)).parsed);
const ID=+(process.argv[3]||152);
const e=M.edges.get(ID);
const P=v=>M.vertices.get(v);
const sd=c=>c?{type:c.type,node:c.node,...(c.type==='trimmed'?{t0:c.t0,t1:c.t1,p0:c.p0,p1:c.p1,basisSense:c.basisSense,basis:sd(c.basis)}:{}),
  ...(c.type==='spcurve'?{surface:c.surface.type,surfNode:c.surface.node,basisType:c.surface.basis&&c.surface.basis.type,nctrl:c.c2.ctrl.length,deg:c.c2.degree,range:G.curveRange(c),closed:c.c2.closed,periodic:c.c2.periodic,tol:c.tolerance}:{})}:null;
console.log('edge',ID,'v',e.v,'sameSense',e.sameSense,'tol',e.tolerance,'tolerant',e.tolerant);
console.log('curve',JSON.stringify(sd(e.curve)));
for(const pc of e.pcurves)console.log('fin face',pc.face,'sameSense',pc.sameSense,JSON.stringify(sd(pc.curve)),'same c2 as edge?',(pc.curve.type==='trimmed'?pc.curve.basis:pc.curve).c2===(e.curve.type==='trimmed'?e.curve.basis:e.curve).c2);
const p0=P(e.v[0]).p,p1=P(e.v[1]).p;
console.log('vertex',e.v[0],p0,'tol',P(e.v[0]).tolerance);
console.log('vertex',e.v[1],p1,'tol',P(e.v[1]).tolerance);
const tc=e.curve,c=tc.type==='trimmed'?tc.basis:tc;
// trim ends: parameter -> point, compared with the vertices and with the stored points
if(tc.type==='trimmed'){
  for(const [k,t,pt] of [['t0',tc.t0,tc.p0],['t1',tc.t1,tc.p1]]){const q=G.curvePoint(c,t);
    console.log(k,t,'C(t)=',q.map(x=>x.toFixed(9)).join(','),'|C-stored|',G.dist(q,pt).toExponential(3),'|C-v0|',G.dist(q,p0).toExponential(3),'|C-v1|',G.dist(q,p1).toExponential(3));}
}
// projection (the converter's), and the full distance profile along the curve: every local minimum
const [a,b]=G.curveRange(c);
for(const [name,p] of [['v0',p0],['v1',p1]]){
  const r=G.curveProject(c,p);console.log('curveProject',name,'t',r.t,'d',r.d.toExponential(3));
  const K=20000;let prev=Infinity,prev2=Infinity,mins=[];
  const f=t=>G.dist(G.curvePoint(c,t),p);
  for(let i=0;i<=K;i++){const t=a+(b-a)*i/K,d=f(t);if(i>=2&&prev<prev2&&prev<=d)mins.push(a+(b-a)*(i-1)/K);prev2=prev;prev=d;}
  if(f(a)<f(a+(b-a)/K))mins.unshift(a);if(f(b)<f(b-(b-a)/K))mins.push(b);
  // refine each by golden section
  const ref=mins.map(t0=>{let lo=Math.max(a,t0-(b-a)/K),hi=Math.min(b,t0+(b-a)/K);for(let k=0;k<200;k++){const m1=lo+(hi-lo)*0.382,m2=lo+(hi-lo)*0.618;if(f(m1)<f(m2))hi=m2;else lo=m1;}const t=(lo+hi)/2;return {t,d:f(t)};}).sort((x,y)=>x.d-y.d);
  console.log('  local minima (dense 20000 + golden):',ref.slice(0,6).map(x=>'t='+x.t.toFixed(9)+' d='+x.d.toExponential(3)).join('; '));
}
// samples per turn: how many of curveProject's samples fall per revolution around the axis
const nS=Math.max(64,c.c2.ctrl.length*16);console.log('curveProject samples N',nS,'range',a,b);
// fits
for(const [name,opt] of [['main fit',{tolerance:1e-8,vertexTolerance:[P(e.v[0]).tolerance,P(e.v[1]).tolerance]}]]){
  try{const r=F.edgeCurve(e,c,p0,p1,opt);const [x,y]=G.curveRange(r.curve);
    const q0=G.curvePoint(r.curve,r.t0),q1=G.curvePoint(r.curve,r.t1);
    console.log(name,'('+R+')','error',r.error.toExponential(3),'t0',r.t0,'t1',r.t1,'start-v0',G.dist(q0,p0).toExponential(3),'end-v1',G.dist(q1,p1).toExponential(3));
    // independent check of the fit: distance of fit samples to the face surfaces (exact) and arc length
    let L=0,prevq=null,dmax=0;for(let k=0;k<=400;k++){const q=G.curvePoint(r.curve,x+(y-x)*k/400);if(prevq)L+=G.dist(q,prevq);prevq=q;}
    console.log('  fitted curve length',L.toExponential(6));
    for(const f of M.faces.filter(f=>f.loops.some(l=>l.coedges.some(co=>co.edge===ID)))){let mx=0;
      for(let k=0;k<=200;k++){const q=G.curvePoint(r.curve,x+(y-x)*k/200);try{mx=Math.max(mx,Math.abs(G.surfaceDistance(f.surface,q).d));}catch(err){mx=NaN;}}
      console.log('  face',f.id,f.surface.type,'max |dist| of fit to face surface',mx.toExponential(3));}
  }catch(err){console.log(name,'threw',err.message);}
}
// arc length of the SP_CURVE between the trim parameters, as the reference length
if(tc.type==='trimmed'){let L=0,pq=null;for(let k=0;k<=4000;k++){const q=G.curvePoint(c,tc.t0+(tc.t1-tc.t0)*k/4000);if(pq)L+=G.dist(q,pq);pq=q;}console.log('SP_CURVE length over the trim',L.toExponential(6));}
