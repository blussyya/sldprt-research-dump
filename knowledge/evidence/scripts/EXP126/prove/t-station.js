// Claim 2 side check: where edge 1371's fitted end (at vertex 2017) sits along the spine of blend
// 4584, relative to the spine's T limit (the ill-conditioned stretch found by t-end2.js / t-map.js).
'use strict';
const fs=require('fs'),F=require('./ref');
const J=JSON.parse(fs.readFileSync('edges-ddbfd8f.json')),E=J.edges[1371];
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const b=N.faces.find(f=>f.id===2664).surface,sp=b.spine,[OA,OB]=sp.surfaces,T=sp.start.p;
const S=F.twoOffsetSpine(OA.basis,OA.d,OB.basis,OB.d,'bilinear');   // signs + + (chart-corner.js)
const fmt=x=>x.toExponential(2);
for(const f of [1,0.9999,0.999,0.99]){const X=F.curvePt(E.curve,E.t0+(E.t1-E.t0)*f).p,q=S.at(X);
  console.log(`edge fraction ${f}: station c is ${fmt(F.dist(q.c,T))} m from the T limit point; normals there ${fmt(Math.acos(Math.min(1,F.dot(q.nA,q.nB))))} rad apart; residual ${fmt(q.res)}`);}
