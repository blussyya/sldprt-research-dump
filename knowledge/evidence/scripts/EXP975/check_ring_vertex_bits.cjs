'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(v=>p.resolve(v));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),H=require(p.join(reader,'src/container/history')),
 {build}=require(p.join(reader,'src/brep/native')),D=require(p.join(reader,'src/display')),G=require(p.join(reader,'src/geom/eval'));
const tau=2*Math.PI,T=2e-8,E=1e-4,coverage={},rows=[],seen=new Set();
const mod=x=>((x%tau)+tau)%tau;
const gap=(a,b)=>Math.abs(Math.atan2(Math.sin(a-b),Math.cos(a-b)));
const max=x=>Math.max(0,...x),bump=(k,n=1)=>coverage[k]=(coverage[k]??0)+n;
const word=new DataView(new ArrayBuffer(4));
function stepRank(x){
 word.setFloat32(0,x,true);
 const u=word.getUint32(0,true);
 return u<0x80000000?u+0x80000000:0xffffffff-u;
}
function candidate(face,M){
 const s=face.surface;
 if(s.type!=='cylinder'||face.loops.length!==2)return null;
 const rings=[];
 for(const L of face.loops){
  if(L.coedges.length!==1)return null;
  const e=M.edges.get(L.coedges[0].edge),c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  if(c.type!=='circle'||e.v||!c.x||!c.n||Math.abs(c.r-s.r)>1e-9||G.norm(G.cross(c.n,s.a))>1e-11)return null;
  const offset=G.sub(c.c,s.p),t=G.dot(offset,s.a);
  if(G.norm(G.cross(offset,s.a))>1e-9)return null;
  rings.push({t,curve:c,phase:mod(Math.atan2(G.dot(c.x,G.cross(s.a,s.x)),G.dot(c.x,s.x))),normalDot:G.dot(c.n,s.a)});
 }
 rings.sort((a,b)=>a.t-b.t);
 if(rings[1].t-rings[0].t<1e-6)return null;
 return {face,s,rings};
}
function collect(F){
 return Array.from({length:F.vertexCount},(_,i)=>Array.from(F.vertices.slice(i*3,i*3+3)));
}
function matches(W,V){
 const {s,rings}=W,Y=G.cross(s.a,s.x),points=[[],[]];
 for(const x of V){
  const q=G.sub(x,s.p),h=G.dot(q,s.a),a=G.dot(q,s.x),b=G.dot(q,Y);
  if(Math.abs(Math.hypot(a,b)-s.r)>T)return null;
  const id=Math.abs(h-rings[0].t)<=T?0:Math.abs(h-rings[1].t)<=T?1:-1;
  if(id<0)return null;
  const theta=mod(Math.atan2(b,a));
  points[id].push([theta,x]);
 }
 return points.every(p=>p.length>=9)?points:null;
}
function test(samples,edge,s){
 const points=[];
 for(const [a]of samples)if(!points.some(b=>gap(a,b)<=E/4))points.push(a);
 if(points.length<9)return null;
 points.sort((a,b)=>a-b);
 const g=points.map((x,i)=>(i===points.length-1?points[0]+tau:points[i+1])-x);
 const n=Math.round(tau/max(g)),step=tau/n;
 if(n<8||n>points.length||Math.abs(max(g)-step)>E)return null;
 const nearest=x=>Math.min(...points.map(v=>gap(v,x)));
 const base=Array.from({length:n},(_,i)=>i*step);
 if(base.some(x=>nearest(x)>E))return null;
 const excess=points.filter(v=>base.every(x=>gap(x,v)>E));
 const extra=base.some(x=>gap(x,edge.phase)<=E)?[]:[edge.phase];
 if(extra.length!==excess.length||extra.some(a=>excess.every(b=>gap(a,b)>E)))return null;
 const circle=edge.curve,y=G.cross(s.a,s.x),circleY=G.cross(circle.n,circle.x);
 const out={n,vertices:samples.length,unique:points.length,extra:extra.length,counts:{},maxDoubleMetres:{},
            wrongProbes:0,afterRoundingMetres:0,nonExactByFloatSteps:[0,0,0],zeroCases:[0,0,0,0],mismatchingComponentMaxMagnitude:0};
 const centre=G.add(s.p,G.mul(s.a,edge.t));
 const from=(c,a,b,r,t)=>G.add(c,G.mul(G.add(G.mul(a,Math.cos(t)),G.mul(b,Math.sin(t))),r));
 const normalSign=G.dot(circle.n,s.a)>=0?1:-1;
 for(const [u,p]of samples){
  const station=[...base,...extra].filter(a=>gap(u,a)<=E);
  if(station.length!==1)return null;
  const [t]=station,isExtra=extra.length&&t===extra[0];
  const angle=normalSign*Math.atan2(Math.sin(t-edge.phase),Math.cos(t-edge.phase));
  const d=from(centre,s.x,y,s.r,t),T1=Math.atan2(Math.sin(t),Math.cos(t)),
   wrap=from(centre,s.x,y,s.r,T1),
   quarter=Math.round(t/(Math.PI/2)),cardinal=Math.abs(t-quarter*(Math.PI/2))<=1e-14;
  const cs=[[1,0],[0,1],[-1,0],[0,-1]][quarter%4];
  const exactCardinal=cardinal?G.add(centre,G.mul(G.add(G.mul(s.x,cs[0]),G.mul(y,cs[1])),s.r)):d;
  const truths={
   cylinder:d,
   exactCardinal,
   signedAngle:wrap,
   nearWorldZero:d.map(x=>Math.abs(x)<1e-14?0:x),
   trimCentre:from(circle.c,s.x,y,circle.r,t),
   trimChart:from(circle.c,circle.x,circleY,circle.r,angle),
   floatAngle:from(centre,s.x,y,s.r,Math.fround(t)),
   directTrimAnchor:isExtra?G.add(circle.c,G.mul(circle.x,circle.r)):from(circle.c,s.x,y,circle.r,t)
  };
  for(const [name,xyz]of Object.entries(truths)){
   const f=xyz.map(Math.fround),k=out.counts[name]??=[0,0,0],err=out.maxDoubleMetres;
   k[0]+=f.every((x,i)=>Object.is(x,p[i]));
   k[1]+=f.every((x,i)=>x===p[i]);
   k[2]+=f.every((x,i)=>Math.abs(x-p[i])<=1e-9);
   err[name]=Math.max(err[name]??0,G.dist(xyz,p));
   if(name==='cylinder'){
    out.afterRoundingMetres=Math.max(out.afterRoundingMetres,G.dist(f,p));
    const d=max(f.map((v,i)=>Math.abs(stepRank(v)-stepRank(p[i]))));
    if(d){
     out.nonExactByFloatSteps[d===1?0:d<=4?1:2]++;
     for(let j=0;j<3;j++){
      const a=f[j],b=p[j];if(Object.is(a,b))continue;
      out.zeroCases[(a===0?1:0)+(b===0?2:0)]++;
      out.mismatchingComponentMaxMagnitude=Math.max(out.mismatchingComponentMaxMagnitude,Math.abs(a),Math.abs(b));
     }
    }
   }
  }
  const wrong=from(circle.c,s.x,y,circle.r,t+step/3).map(Math.fround);
  out.wrongProbes+=wrong.every((x,i)=>Object.is(x,p[i]));
 }
 return out;
}
for(const root of roots){
 for(const n of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(root,n)),h=createHash('sha256').update(raw).digest('hex');
  if(seen.has(h))continue;
  seen.add(h);bump('files');
  let stage='streams';
  try{
   const all=P.streams(raw,codec),info=H.saved(Object.keys(all),k=>all[k]);
   const code=info.version??info.history.at(-1)?.version??null;
   const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
   stage='partition';
   const Q=P.extractPrimary(raw,native,codec);
   if(Q.candidates.length!==1&&Q.chosenBy!=='Header2'){bump('unclearConfiguration');continue;}
   const current=P.assemble(native,Q.name,codec,{});
   if(current.parsed.error){bump('nativeParseError');continue;}
   stage='native';
   const M=build(current.parsed),C=M.faces.map(f=>candidate(f,M)).filter(Boolean);
   bump('fullTwoRingNativeFaces',C.length);
   if(!C.length)continue;
   stage='display';
   const d=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate),used=new Set();
   for(const df of d.faces){
    const V=collect(df);
    if(V.length<18)continue;
    const hits=C.flatMap(c=>{const points=matches(c,V);return points?[{c,points}]:[];});
    if(hits.length!==1){if(hits.length>1)bump('ambiguousMeshFace');continue;}
    const {c,points}=hits[0];
    if(used.has(c.face.id)){bump('repeatedMeshFace');continue;}
    used.add(c.face.id);bump('matchedDisplayFaces');
    const checks=points.map((a,i)=>test(a,c.rings[i],c.s));
    bump('matchedRings',checks.length);
    bump('baseGridsLocated',checks.filter(Boolean).length);
    rows.push({file:h,code,face:c.face.id,r:c.s.r,checks});
   }
  }catch(e){bump(stage+'Failed');}
 }
}
console.log(JSON.stringify({coverage,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,2));
