// Claim 1 detail for one fit: (a) radial error sampled densely over a u window, (b) the section arc
// angle and the boundary rows' distance to the exact contact curves along u near the far end, with
// the spine stations of the face's vertices, (c) where the converter's contact points sit in the
// supports' parameter ranges (fit-face.js's 41 stations).
// usage: node face-detail.js <fit json> <u from> <u to> <n>
'use strict';
const fs=require('fs');
const F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2])),ua=+process.argv[3],ub=+process.argv[4],NU=+process.argv[5];
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const face=N.faces.find(f=>f.id===J.face),b=face.surface,r=Math.abs(b.range[0]),sp=b.spine,[OA,OB]=sp.surfaces;
const sg=O=>O.basis.sense===-1?-1:1;
const S=F.twoOffsetSpine(OA.basis,sg(OA)*OA.d,OB.basis,sg(OB)*OB.d,'bilinear');
const sup0=b.surfaces[0].node===OA.basis.node?'A':'B',sup1=sup0==='A'?'B':'A',P=(q,s)=>s==='A'?q.qA:q.qB;
const fmt=x=>x.toExponential(2),fsp=J.spine,[t0,t1]=J.uRange;
const surf={du:J.surface.du,dv:J.surface.dv,ctrl:J.surface.ctrl,weights:J.surface.weights,ku:J.surface.ku,kv:J.surface.kv};
console.log(`face ${J.face} (${J.root.split('/').pop()}), u window [${ua}, ${ub}] with ${NU+1} sections`);
// the face's vertices: spine parameter of the nearest fitted-spine point at distance r
for(const l of face.loops)for(const co of l.coedges){const e=N.edges.get(co.edge);for(const vid of e.v||[]){const V=N.vertices.get(vid).p;
  let best={d:Infinity};for(let k=0;k<=4000;k++){const t=k/4000,d=Math.abs(F.dist(F.curvePt(fsp,t).p,V)-r);if(d<best.d)best={d,t};}
  console.log(`  vertex ${vid} (edge ${e.id}): nearest section t ${best.t.toFixed(4)} = u ${((best.t-t0)/(t1-t0)).toFixed(4)}, |V - c| - r ${fmt(best.d)} m`);}}
let sec=null,mx={d:0},bad=0;const rows=[];
for(let i=0;i<=NU;i++){const u=ua+(ub-ua)*i/NU,t=t0+(t1-t0)*u,Xs=F.curvePt(fsp,t).p;sec=S.at(Xs,sec&&sec.x,'feet');
  let rm=0;for(let j=0;j<=40;j++){const v=j/40,X=F.ev(surf,u,v).p,q=S.at(X,sec.x,'direct'),d=Math.abs(F.dist(X,q.c)-r);if(q.res>1e-13){bad++;continue;}rm=Math.max(rm,d);if(d>mx.d)mx={d,u,v};}
  const a0=F.unit(F.sub(P(sec,sup0),sec.c)),a1=F.unit(F.sub(P(sec,sup1),sec.c)),th=Math.acos(Math.min(1,F.dot(a0,a1)));
  let b0=null,b1=null;if(i%Math.max(1,Math.round(NU/40))===0){b0=F.contactCurveDist(S,F.ev(surf,u,0).p,sec.x,sup0).d;b1=F.contactCurveDist(S,F.ev(surf,u,1).p,sec.x,sup1).d;}
  rows.push({u,t,rm,th,b0,b1});}
console.log(`max radial |d| ${fmt(mx.d)} m at u ${mx.u.toFixed(5)} v ${mx.v} (41 v per section; ${bad} samples whose spine solve did not converge, left out)`);
for(const x of rows.filter(x=>x.b0!==null))console.log(`  u ${x.u.toFixed(4)} t ${x.t.toFixed(4)}: arc ${x.th.toExponential(3)} rad (${fmt(x.th*r)} m) | radial ${fmt(x.rm)} | row v=0 to contact ${fmt(x.b0)} | row v=1 to contact ${fmt(x.b1)}`);
// where the converter's contact points are on the supports
for(const i of [0,1]){const s=b.surfaces[i],[u0,u1,v0,v1]=F.range(s);let worst={lat:0};
  for(const k of J.contacts){const p=i?k.p1:k.p0;if(!p)continue;const q=S.at(k.c),side=i?sup1:sup0,seed=side==='A'?{u:q.x[0],v:q.x[1]}:{u:q.x[2],v:q.x[3]};
    const m=F.nearOff(s,0,p,'bilinear',{pad:0.5,grid:40}),e=F.ev(s,m.u,m.v),n=F.unit(F.cross(e.du,e.dv)),w=F.sub(k.c,p),lat=F.norm(F.sub(w,F.mul(n,F.dot(w,n))));
    if(lat>worst.lat)worst={lat,u:m.u,v:m.v,d:m.d,t:k.t,my:seed};}
  if(worst.u!==undefined)console.log(`converter contact on support ${i} (bspline ${s.node}, u[${u0},${u1}] v[${v0.toFixed(4)},${v1.toFixed(4)}]): worst at t ${worst.t.toFixed(4)}: point at (u ${worst.u.toFixed(5)}, v ${worst.v.toFixed(5)}) ${fmt(worst.d)} m off the support, c - p off the normal by ${fmt(worst.lat)} m; the true foot is at (u ${worst.my.u.toFixed(5)}, v ${worst.my.v.toFixed(5)})`);}
