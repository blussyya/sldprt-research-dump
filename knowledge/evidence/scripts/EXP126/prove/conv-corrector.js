// Claim 1 diagnostic (uses the converter's own code on purpose): where does ddbfd8f's reported
// spine error of 6.645e-8 m come from? Runs the converter's corrector (Fit.corrector, the point
// function its spine fit is checked against) from points of its own fitted spine, in the plane
// normal to the fitted tangent, and reports how far the corrected point is from the fitted spine,
// from my exact spine (traced backwards as in t-end2.js), and from both offsets.
'use strict';
const fs=require('fs'),F=require('./ref');
const R='/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/prove126-ddbfd8f';
const Fit=require(R+'/src/brep/fit'),G=require(R+'/src/geom/eval');
const J=JSON.parse(fs.readFileSync('fit-2664-ddbfd8f.json')),fsp=J.spine;
const N=F.load(R),b=N.faces.find(f=>f.id===2664).surface,sp=b.spine,[OA,OB]=sp.surfaces,T0=sp.start.p;
const S=F.twoOffsetSpine(OA.basis,OA.d,OB.basis,OB.d,'bilinear');
const fmt=x=>x.toExponential(2);
const ts=[];for(let k=0;k<=40;k++)ts.push(0.0015*k/40);for(let k=1;k<=20;k++)ts.push(0.0015+0.9985*k/20);
// my exact branch, traced backwards from t = 0.002
// (backwards from t = 0.002 for t <= 0.002, forwards with local feet beyond it)
const mine=new Map();{const x0=S.at(F.curvePt(fsp,0.002).p).x;let x=x0;
  for(const t of ts.filter(t=>t<=0.002).sort((a,b)=>b-a)){const q=S.at(F.curvePt(fsp,t).p,x,'direct');if(q.res<1e-15)x=q.x;mine.set(t,q);}
  x=x0;for(const t of ts.filter(t=>t>0.002).sort((a,b)=>a-b)){const q=S.at(F.curvePt(fsp,t).p,x,'feet');x=q.x;mine.set(t,q);}}
let mx={d:0};
console.log(' t         |X-T|     corrector->fitted  corrector->mine  corrector off A / B   fitted->mine');
for(const t of ts){const X=F.curvePt(fsp,t).p,Tn=F.unit(F.curvePt(fsp,t).d);let Y=null,err='';
  try{Y=Fit.corrector(OA,OB,X,Tn,new Map());}catch(e){err=e.message.slice(0,60);}
  const q=mine.get(t);
  if(!Y){console.log(` ${t.toFixed(5)}  ${fmt(F.dist(X,T0))}  corrector threw: ${err}`);continue;}
  const nf=F.curveNear(fsp,Y,null,t),dA=F.nearOff(OA.basis,OA.d,Y,'bilinear',{seed:{u:q.x[0],v:q.x[1]}}).d,dB=F.nearOff(OB.basis,OB.d,Y,'bilinear',{seed:{u:q.x[2],v:q.x[3]}}).d;
  const qm=S.at(Y,q.x,'direct');
  if(nf.d>mx.d)mx={d:nf.d,t};
  console.log(` ${t.toFixed(5)}  ${fmt(F.dist(X,T0))}  ${fmt(nf.d)}          ${fmt(F.dist(Y,qm.c))}         ${fmt(dA)} / ${fmt(dB)}   ${fmt(F.dist(X,q.c))}`);}
console.log(`largest corrector-to-fitted-spine distance: ${fmt(mx.d)} m at t ${mx.t}`);
