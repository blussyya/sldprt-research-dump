// Claim 1, the touching (T) end of the spine: the fitted spine and fitted patch of a face next to
// the spine's T limit, where the two offsets touch and the intersection is ill-conditioned. Prints,
// per sample, the distance to my exact spine, the solver residual, the angle between the offsets'
// normals, and residual / sin(angle) (how far an exact point could move for that residual).
// usage: node t-end.js <fit json>
'use strict';
const fs=require('fs');
const F=require('./ref');
const J=JSON.parse(fs.readFileSync(process.argv[2]));
const N=F.load('/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f');
const b=N.faces.find(f=>f.id===J.face).surface,r=Math.abs(b.range[0]),sp=b.spine,[OA,OB]=sp.surfaces;
const sg=O=>O.basis.sense===-1?-1:1;   // checked against the chart in chart-corner.js
const S=F.twoOffsetSpine(OA.basis,sg(OA)*OA.d,OB.basis,sg(OB)*OB.d,'bilinear');
const fmt=x=>x.toExponential(2),fsp=J.spine,[t0,t1]=J.uRange;
const Tp=sp.start&&sp.start.type==='T'?sp.start.p:null;
console.log(`face ${J.face} (${J.root.split('/').pop()}); T limit at the spine start: ${!!Tp}`);
const surf={du:J.surface.du,dv:J.surface.dv,ctrl:J.surface.ctrl,weights:J.surface.weights,ku:J.surface.ku,kv:J.surface.kv};
let prev=null,mx={d:0};
const sol=X=>{let q=S.at(X,prev,'feet');for(let k=0;k<3&&q.res>1e-15;k++){const q2=S.at(X,q.x,'direct');if(q2.res<q.res)q=q2;else break;}prev=q.x;return q;};
console.log(' t          |X-T|     d spine    residual   angle(nA,nB)  res/sin');
for(let k=0;k<=60;k++){const t=0.002*k/60,X=F.curvePt(fsp,t).p,q=sol(X),d=F.dist(X,q.c),ang=Math.acos(Math.min(1,F.dot(q.nA,q.nB)));
  if(d>mx.d)mx={d,t,res:q.res,ang};
  if(k%3===0)console.log(` ${t.toFixed(6)}  ${fmt(Tp?F.dist(X,Tp):0)}  ${fmt(d)}  ${fmt(q.res)}  ${fmt(ang)}  ${fmt(q.res/Math.max(1e-300,Math.sin(ang)))}`);}
console.log(`max over t in [0, 0.002]: ${fmt(mx.d)} m at t ${mx.t.toFixed(6)} (residual ${fmt(mx.res)}, normals ${fmt(mx.ang)} rad apart)`);
// the fitted patch next to the T end (u = 0 is t = t0)
let w={d:0};prev=null;
for(let i=0;i<=80;i++){const u=0.003*i/80,t=t0+(t1-t0)*u,Xs=F.curvePt(fsp,t).p,sec=sol(Xs);
  for(const v of [0,0.25,0.5,0.75,1]){const X=F.ev(surf,u,v).p,q=S.at(X,sec.x,'direct'),d=Math.abs(F.dist(X,q.c)-r);if(d>w.d)w={d,u,v,t,res:q.res};}}
console.log(`fitted patch, u in [0, 0.003] (81 x 5 samples): max radial |d| ${fmt(w.d)} m at u ${w.u.toFixed(5)} (t ${w.t.toFixed(6)}) v ${w.v}, residual ${fmt(w.res)}`);
