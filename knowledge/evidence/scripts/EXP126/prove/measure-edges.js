// Claims 2, 4, 5: measure a converter copy's fitted edge curves (fit-edges.js output) against my
// exact curves, both ways:
//   1371  contact of blend 4584 (face 2664) on bspline 4589: ref.twoOffsetSpine + contactCurveDist
//   11196 contact of blend 15483 on its support 0 (offset 15507): ref.creaseBall + contactCurveDist
//   11197, 11180  on the crease 16795 (offset 15481 x bspline 15500): distance to the crease, solved
//         in the normal plane through each point (ref.twoOffsetSpine with the second offset 0)
// usage: node measure-edges.js <edges json> [edge ids, comma separated]
'use strict';
const fs=require('fs');
const F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2])),only=process.argv[3]?process.argv[3].split(',').map(Number):null;
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const fmt=x=>x.toExponential(2);
console.log(`edges fitted by ${J.root.split('/').pop()}`);
// ---- exact references ----
const sgnFrom=(s,d,X)=>[1,-1].map(g=>({g,d:F.nearOff(s,g*d,X,'bilinear',{pad:1}).d})).sort((a,c)=>a.d-c.d)[0].g;
function ref1371(){const b=N.faces.find(f=>f.id===2664).surface,sp=b.spine,[OA,OB]=sp.surfaces;
  const gA=sgnFrom(OA.basis,OA.d,sp.chart[3]),gB=sgnFrom(OB.basis,OB.d,sp.chart[3]);
  const S=F.twoOffsetSpine(OA.basis,gA*OA.d,OB.basis,gB*OB.d,'bilinear');
  const side=OA.basis.node===4589?'A':'B';
  return {S,side,T:sp.start&&sp.start.type==='T'?sp.start.p:null,
    dist:(X,st)=>{const sec=S.at(X,st.x,st.x?'feet':undefined);st.x=sec.x;const m=F.contactCurveDist(S,X,sec.x,side);return {d:m.d,res:sec.res};},
    exactPts:(n,st)=>{const fsp=J.faces[2664]?J.faces[2664].spine:null;return null;}};}
function refCrease(){const b=N.faces.find(f=>f.id===13171).surface,sup0=b.surfaces[0],cr=b.surfaces[1],sp=b.spine,K=cr.spine;
  const KA=K.surfaces[0],KB=K.surfaces[1],sKA=KA.basis,sKB=KB;   // offset 15481 of 15923, bspline 15500
  const gK=sgnFrom(sKA,KA.d,K.chart[5]),SK=F.twoOffsetSpine(sKA,gK*KA.d,sKB,0,'bilinear');
  const OA=sp.surfaces.find(s=>s.type==='offset'),gA=sgnFrom(OA.basis,OA.d,sp.chart[4]),r=Math.abs(b.range[0]);
  const d0=[1,-1].map(g=>g*Math.abs(sup0.d)).find(x=>Math.abs(Math.abs(gA*OA.d-x)-r)<1e-12);
  const SB=F.creaseBall(OA.basis,gA*OA.d,d0,sKA,gK*KA.d,sKB,0,r,'bilinear');
  return {SK,SB};}
const R1=ref1371(),RC=refCrease();
// controls for the crease distance: crease chart points (0) and points built 1e-7 off the crease
{const K=N.faces.find(f=>f.id===13171).surface.surfaces[1].spine;let z=0,o=0;
  for(const X of K.chart.slice(1,-1)){const q=RC.SK.at(X);z=Math.max(z,F.dist(q.c,X));const n=F.unit(F.cross(q.T,q.nA)),Y=F.add(q.c,F.mul(n,1e-7));o=Math.max(o,Math.abs(F.dist(RC.SK.at(Y,q.x,'feet').c,Y)-1e-7));}
  console.log(`control: crease chart points read ${fmt(z)} m from my crease; points built 1e-7 off it read 1e-7 within ${fmt(o)} m`);}
// a vertex lies on its edge's curve within its tolerance
function exactDist(eid,X,st){
  if(eid===1371)return R1.dist(X,st);
  if(eid===11196){const sec=RC.SB.at(X,st.x,st.x?'feet':undefined);st.x=sec.x;const m=F.contactCurveDist(RC.SB,X,sec.x,'A');return {d:m.d,res:sec.res};}
  const q=RC.SK.at(X,st.x,st.x?'feet':undefined);st.x=q.x;return {d:F.dist(X,q.c),res:q.res};}
for(const [eid,E] of Object.entries(J.edges)){const id=+eid;if(only&&!only.includes(id))continue;
  const c=E.curve,lo=Math.min(E.t0,E.t1),hi=Math.max(E.t0,E.t1);
  console.log(`\nedge ${id}${E.face?' (on the fit of face '+E.face+')':''}: converter reports ${fmt(E.error)} m${E.fromFin?', fitted from the fin on face '+E.fromFin:''}; ${c.ctrl.length} control points, degree ${c.degree}`);
  // vertices
  for(const [k,vid] of E.v.entries()){const V=N.vertices.get(vid),st={};const d=exactDist(id,V.p,st).d,end=F.curvePt(c,k===0?E.t0:E.t1).p;
    console.log(`  vertex ${vid} (tol ${fmt(V.tolerance||1e-8)}): ${fmt(d)} m from the exact curve (control: within its tolerance: ${d<=(V.tolerance||1e-8)}); the fitted curve's end is ${fmt(F.dist(end,V.p))} m from it and ${fmt(exactDist(id,end,{}).d)} m from the exact curve`);}
  // fitted -> exact
  const M=2000;let st={},mx={d:0},over=0,maxRes=0;const rows=[];
  for(let i=0;i<=M;i++){const t=E.t0+(E.t1-E.t0)*i/M,X=F.curvePt(c,t).p,m=exactDist(id,X,st);maxRes=Math.max(maxRes,m.res);rows.push(m.d);if(m.d>1e-8)over++;if(m.d>mx.d)mx={d:m.d,i};}
  const T=id===1371?R1.T:null;
  console.log(`  fitted -> exact (${M+1} samples, edge start to end): max ${fmt(mx.d)} m at fraction ${(mx.i/M).toFixed(4)}; ${over} samples over 1e-8 m; worst solver residual ${fmt(maxRes)}`);
  const bands=[[0,0.01],[0.01,0.1],[0.1,0.5],[0.5,0.9],[0.9,0.99],[0.99,1]];
  console.log('  max by fraction band: '+bands.map(([a,z])=>`[${a},${z}] ${fmt(Math.max(...rows.filter((_,i)=>i/M>=a&&i/M<=z)))}`).join('  '));
  if(T){const X=F.curvePt(c,E.t1).p;console.log(`  (edge end ${E.v[1]} is ${fmt(F.dist(N.vertices.get(E.v[1]).p,T))} m from the spine's T limit point)`);}
  // exact -> fitted: exact points on the curve between the vertices, via stations along it
  {let st2={},mx2={d:0},tseed=E.t0;const P=[];
    // walk: exact curve points nearest to the fitted samples, then their distance to the fitted curve
    for(let i=0;i<=400;i++){const X=F.curvePt(c,E.t0+(E.t1-E.t0)*i/400).p;let Y;
      if(id===1371){const sec=R1.S.at(X,st2.x,st2.x?'feet':undefined);st2.x=sec.x;Y=R1.side==='A'?sec.qA:sec.qB;}
      else if(id===11196){const sec=RC.SB.at(X,st2.x,st2.x?'feet':undefined);st2.x=sec.x;Y=sec.qA;}
      else{const q=RC.SK.at(X,st2.x,st2.x?'feet':undefined);st2.x=q.x;Y=q.c;}
      const m=F.curveNear(c,Y,null,E.t0+(E.t1-E.t0)*i/400);if(m.d>mx2.d)mx2={d:m.d,i};}
    console.log(`  exact -> fitted (401 exact points, each in the section plane of a fitted sample): max ${fmt(mx2.d)} m at fraction ${(mx2.i/400).toFixed(4)}`);}
}
