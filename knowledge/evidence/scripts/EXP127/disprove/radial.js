// Radial check against the exact pipe: for fitted surface points X (rows v = 0 .. 1), the exact
// spine point on the plane through X normal to the exact spine tangent (own solver), and |X - c| - r.
// This is the 7c6e777 converter's own kind of check, but against the exact spine, not its fitted one.
// usage: node radial.js <converter root> <part> <faceId> <fit.json> <march.json> [nU]
'use strict';
const fs=require('fs');const [R,part,fid,fitp,marchp,nUS]=process.argv.slice(2);
const {readBrep}=require(R+'/src');const Nm=require(R+'/src/brep/native').build(readBrep(fs.readFileSync(part)).parsed);
const {surf,dist,sub,add,mul,dot,cross,norm,unit}=require('./nurbs');const {blendSolver}=require('./exact');
const f=Nm.faces.find(x=>x.id===+fid),b=f.surface,r=Math.abs(b.range[0]);let sp=b.spine;if(sp.type==='trimmed')sp=sp.basis;
const a=JSON.parse(fs.readFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/signs-${fid}.json`));
const Sv=blendSolver(b.surfaces,r,a);const FIT=JSON.parse(fs.readFileSync(fitp)),S=FIT.surface,M=JSON.parse(fs.readFileSync(marchp)).stations;for(const m of M)m.n=Sv.state(m.x).n;
const Tl=[sp.start,sp.end].find(x=>x&&x.type==='T'),T0=Tl?Tl.p:null;let kT=-1;if(T0){let bd=Infinity;M.forEach((m,k)=>{const d=dist(m.c,T0);if(d<bd){bd=d;kT=k;}});}
const sT=kT>=0?M[kT].s:Infinity;
// past the T end the march runs on along the other branch of the intersection: not the blend's
if(kT>=0)M.length=kT+1;
const nU=+(nUS||2000);const us=new Set();for(let k=0;k<=nU;k++)us.add(k/nU);for(let e=-10;e<=-2;e+=0.25)us.add(Math.pow(10,e));for(let k=1;k<300;k++)us.add(k*1e-5);
const U=[...us].sort((x,y)=>x-y);const res=[];
for(const u of U)for(const v of [0,0.1,0.25,0.5,0.75,0.9,1]){const X=surf(S,u,v).p;
  // nearest station by centre distance - r
  let bd=Infinity,bk=0;M.forEach((m,k)=>{const d=Math.abs(dist(m.c,X)-r)+dist(m.c,X)*0;if(d<bd){bd=d;bk=k;}});
  // choose the station whose plane is nearest X: minimise |(X - c).T|
  bd=Infinity;M.forEach((m,k)=>{if(Math.abs(dist(m.c,X)-r)>1e-4)return;let T=unit(cross(m.n[0],m.n[1]));const d=Math.abs(dot(sub(X,m.c),T));if(d<bd){bd=d;bk=k;}});
  let T=unit(cross(M[bk].n[0],M[bk].n[1]));if(bk+1<M.length&&dot(T,sub(M[bk+1].c,M[bk].c))<0)T=mul(T,-1);
  let B=Sv.ballSt(c=>dot(sub(c,X),T),M[bk].x);
  // re-aim the plane at the exact tangent there, once
  const T2=unit(cross(B.n[0],B.n[1]));B=Sv.ballSt(c=>dot(sub(c,X),T2),B.x);
  const s=M[bk].s+dot(sub(B.c,M[bk].c),T);let clamped=false;
  if(s>sT){clamped=true;B=M[kT];}
  res.push({u,v,e:clamped?dist(X,B.c)-r:dist(X,B.c)-r,clamped,s,arcT:sT-s,res:B.res});}
const fmt=x=>x.toExponential(2);
console.log('face',fid,fitp.split('/').pop(),'points',res.length,'max solver res',fmt(Math.max(...res.map(q=>q.res))));
const w=res.reduce((x,y)=>Math.abs(y.e)>Math.abs(x.e)?y:x);console.log('max |radial| over the whole fit',fmt(w.e),'at u',w.u.toExponential(3),'v',w.v,w.clamped?'(past the T end)':'','arc to T end',fmt(w.arcT));
for(const [lo,hi] of [[-1,0],[0,2.3e-6],[2.3e-6,5e-6],[5e-6,2e-5],[2e-5,1]]){const sel=res.filter(q=>q.arcT>=lo&&q.arcT<hi);if(!sel.length)continue;const w=sel.reduce((x,y)=>Math.abs(y.e)>Math.abs(x.e)?y:x);
  console.log(`  arc to exact T end in [${fmt(lo)},${fmt(hi)}): n ${sel.length}, max |radial| ${fmt(w.e)} at u ${w.u.toExponential(3)} v ${w.v}, over 1e-8: ${sel.filter(q=>Math.abs(q.e)>1e-8).length}`);}
fs.writeFileSync(`/tmp/claude-0/-home-user/07cc0b43-8431-53bf-9c6e-c1eac6d58a3f/scratchpad/out/radial-${fitp.split('/').pop()}`,JSON.stringify(res));
