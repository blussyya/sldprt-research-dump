// Claims 4 and 5, set-up and controls for blend 15483 (faces 13171 and 13093): a 2 mm ball between
// offset 15507 (of bspline 15506) and the radius-0 blend 15482, whose spine 16795 is the crease
// offset(15923) x bspline 15500. Finds the offsets' signs from Parasolid's chart points, checks that
// my solvers reproduce the chart points of the crease (16795) and of the ball's spine (16794), and
// says which contact each claimed edge's vertices lie on.
'use strict';
const F=require('./ref');
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const fmt=x=>x.toExponential(2);
const b=N.faces.find(f=>f.id===13171).surface;   // blend 15483
const sup0=b.surfaces[0],cr=b.surfaces[1],sp=b.spine;   // offset 15507, blend 15482, intersection 16794
const K=cr.spine;   // intersection 16795: offset 15481 (of 15923) x bspline 15500
console.log(`blend ${b.node} type ${b.blendType} range ${b.range}; support 0 offset ${sup0.node} d ${sup0.d} of ${sup0.basis.node}; support 1 blend ${cr.node} range ${cr.range}`);
console.log(`spine ${sp.node}: ${sp.surfaces.map(s=>s.type+s.node+(s.type==='offset'?' d '+s.d+' of '+s.basis.node:'')).join(' x ')}; chart ${sp.chart.length}`);
console.log(`crease ${K.node}: ${K.surfaces.map(s=>s.type+s.node+(s.type==='offset'?' d '+s.d+' of '+s.basis.node:'')).join(' x ')}; chart ${K.chart.length}`);
const sgn=(s,d,X)=>[1,-1].map(g=>({g,d:F.nearOff(s,g*d,X,'bilinear',{pad:0.05,grid:60}).d})).sort((a,c)=>a.d-c.d);
// crease: offset of 15923 and plain 15500
const KA=K.surfaces[0],KB=K.surfaces[1],sKA=KA.type==='offset'?KA.basis:KA,dKA=KA.type==='offset'?KA.d:0,sKB=KB.type==='offset'?KB.basis:KB,dKB=KB.type==='offset'?KB.d:0;
const g1=sgn(sKA,dKA,K.chart[5]);console.log(`crease side ${KA.node}: sign along ${sKA.node}'s natural normal ${g1[0].g} (chart5 at ${fmt(g1[0].d)} m, other sign ${fmt(g1[1].d)})`);
const gK=g1[0].g;
let worst=0;for(const X of K.chart){const a=F.nearOff(sKA,gK*dKA,X,'bilinear',{pad:0.05,grid:60}),c=F.nearOff(sKB,dKB,X,'bilinear',{pad:0.05,grid:60});worst=Math.max(worst,a.d,c.d);}
console.log(`  crease chart points (${K.chart.length}) on both surfaces within ${fmt(worst)} m`);
const SK=F.twoOffsetSpine(sKA,gK*dKA,sKB,dKB,'bilinear');let wk=0;for(const X of K.chart){const q=SK.at(X);wk=Math.max(wk,F.dist(q.c,X));}
console.log(`  control: crease solved through each chart point lands on it within ${fmt(wk)} m`);
// ball spine: offset 15478 of 15506 and blend 15480 (pipe round the crease)
const OA=sp.surfaces.find(s=>s.type==='offset'),pipe=sp.surfaces.find(s=>s.type==='blend');
const g2=sgn(OA.basis,OA.d,sp.chart[4]);console.log(`spine side ${OA.node} (d ${OA.d} of ${OA.basis.node}): sign ${g2[0].g} (chart4 at ${fmt(g2[0].d)}, other ${fmt(g2[1].d)}); pipe ${pipe.node} range ${pipe.range}, its spine ${pipe.spine.node===K.node?'is the crease '+K.node:'is NOT the crease'}`);
const gA=g2[0].g,s0sign=sgn(sup0.basis,sup0.d,sp.chart[4]);
const r=Math.abs(b.range[0]);
// support 0's own offset sign: the contact is r from the ball centre towards the support, so
// dA - d0 = +-r along the normal; check which d0 sign does that
const d0=[gA*sup0.d/Math.abs(sup0.d)*Math.abs(sup0.d),-gA*Math.abs(sup0.d)*Math.sign(sup0.d)].find(x=>Math.abs(Math.abs(gA*OA.d-x)-r)<1e-12);
console.log(`support 0: offset ${sup0.d} of ${sup0.basis.node}; along the natural normal the ball centre is at ${gA*OA.d}, the contact at ${d0} (differ by ${Math.abs(gA*OA.d-d0)})`);
const S=F.creaseBall(OA.basis,gA*OA.d,d0,sKA,gK*dKA,sKB,dKB,r,'bilinear');
let ws=0,wr=0,rows=[];for(const [i,X] of sp.chart.entries()){const q=S.at(X);ws=Math.max(ws,F.dist(q.c,X));wr=Math.max(wr,q.res);rows.push(`${i}:${fmt(F.dist(q.c,X))} out ${q.out}`);}
console.log(`  control: ball spine solved through each of the ${sp.chart.length} chart points lands on it within ${fmt(ws)} m (worst residual ${fmt(wr)}); ${rows.join(' ')}`);
// which contact are the claimed edges' vertices on?
for(const eid of [11196,11197,11180,11178]){const e=N.edges.get(eid);
  for(const vid of e.v){const V=N.vertices.get(vid);const a=F.nearOff(sup0.basis,d0,V.p,'bilinear',{pad:0.05,grid:60}),k=SK.at(V.p);
    console.log(`  edge ${eid} vertex ${vid} (tol ${fmt(V.tolerance||1e-8)}): ${fmt(a.d)} m from support 0, ${fmt(F.dist(k.c,V.p))} m from the crease`);}}
