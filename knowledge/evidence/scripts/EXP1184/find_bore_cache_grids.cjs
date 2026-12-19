'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source]=process.argv.slice(2).map(x=>p.resolve(x));
const D=require(reader+'/src/display'),G=require(reader+'/src/geom/eval');
const TAU=2*Math.PI, ANG=4e-5, W=new Map(), counts={}, rows=[];
const bump=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const q of JSON.parse(fs.readFileSync(source))){
 if(!W.has(q.h))W.set(q.h,[]);
 W.get(q.h).push(q);
}
function merge(a) {
 const I=[];
 for(const x of a.sort((a,b)=>a-b))if(!I.length||x-I.at(-1)>ANG)I.push(x);
 if(I.length>1&&I[0]+TAU-I.at(-1)<=ANG)I.pop();
 return I;
}
function fit(a){
 if(a.length<3)return null;
 const step=TAU/a.length;
 const error=Math.max(...a.map((t,i)=>Math.abs(t-a[0]-i*step)));
 return {sectors:a.length,step,error,regular:error<=ANG};
}
function compare(q,F){
 const n=q.normal, cross=G.cross(n,[1,0,0]),u=G.unit(G.norm(cross)>.1?cross:G.cross(n,[0,1,0])),v=G.cross(n,u);
 const samples=[],T=[[],[]];
 let radiusError=0,levelError=0;
 const l=q.computed[0],h=q.computed[1];
 for(let j=0;j<F.vertices.length;j+=3){
  const P=Array.from(F.vertices.slice(j,j+3)),d=G.sub(P,q.center),s=G.dot(d,n),x=G.dot(d,u),y=G.dot(d,v);
  const eps=Math.max(2e-9,2e-7*Math.max(...P.map(Math.abs)),q.radius*3e-5);
  const rd=Math.abs(Math.hypot(x,y)-q.radius),low=Math.abs(s-l),high=Math.abs(s-h);
  if(rd>eps||Math.min(low,high)>eps||Math.abs(low-high)<eps)return null;
  const rail=low<high?0:1,angle=(Math.atan2(y,x)+TAU)%TAU;
  T[rail].push(angle);
  samples.push([rail,angle,P]);
  radiusError=Math.max(radiusError,rd);levelError=Math.max(levelError,Math.min(low,high));
 }
 const grids=T.map(t=>merge(t)),known=grids.map(fit);
 if(known.some(k=>k===null))return null;
 const phase=known[0].sectors===known[1].sectors?grids[0][0]-grids[1][0]:null;
 let mixed=0,positive=0,negative=0,degenerate=0;
 for(let i=0;i<F.triangleIndices.length;i+=3){
  const [a,b,c]=Array.from(F.triangleIndices.slice(i,i+3)).map(j=>samples[j]);
  if(!a||!b||!c)return null;
  if(a[0]!==b[0]||a[0]!==c[0])mixed++;
  const faceNormal=G.cross(G.sub(b[2],a[2]),G.sub(c[2],a[2]));
  const qrad=G.sub(a[2],q.center),P=G.sub(qrad,G.mul(n,G.dot(qrad,n)));
  const sense=G.dot(faceNormal,P);
  if(Math.abs(sense)<1e-21)degenerate++;
  else if(sense>0)positive++;
  else negative++;
 }
 return {known,phase:phase===null?null:Math.abs(phase-known[0].step*Math.round(phase/known[0].step)),
         radiusErrorMetres:radiusError,levelErrorMetres:levelError,mixed,positive,negative,degenerate,
         triangles:F.triangleIndices.length/3,stripLengths:[...F.stripLengths]};
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!file.toLowerCase().endsWith('.sldprt'))continue;
 const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const mesh=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  bump('sourceBores');
  bump('sourceBoreHasCache',+(!!mesh.faces?.length));
  const found=[];
  for(const [i,f]of (mesh.faces??[]).entries()){
   const z=compare(q,f);
   if(z)found.push({displayIndex:i,...z});
  }
  bump('oneGeometricCacheMatch',+(found.length===1));
  bump('multipleGeometricMatches',+(found.length>1));
  if(found.length===1){
   const x=found[0];
   bump('regularBothRails',+x.known.every(k=>k.regular));
   bump('equalRailCounts',+(x.known[0].sectors===x.known[1].sectors));
   bump('equalRailPhase',+(x.phase!==null&&x.phase<=ANG));
   bump('simpleTwoTrianglesPerSector',+(x.triangles===2*x.known[0].sectors&&x.mixed===x.triangles));
   bump('allInwardCylinderWinding',+(x.negative===x.triangles));
  }
  rows.push({h:q.h,i:q.i,code:q.c,owner:q.owner,at:q.at,face:q.face,role:q.role,later:q.later,
             earlier:q.earlier,matches:found});
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify({counts,rows},null,1));
