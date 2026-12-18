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
  rings.push({t,phase:mod(Math.atan2(G.dot(c.x,G.cross(s.a,s.x)),G.dot(c.x,s.x))),normalDot:G.dot(c.n,s.a)});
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
  if(!points[id].some(a=>gap(a,theta)<=E/4))points[id].push(theta);
 }
 return points.every(p=>p.length>=9)?points:null;
}
function test(points,edge){
 points.sort((a,b)=>a-b);
 const g=points.map((x,i)=>(i===points.length-1?points[0]+tau:points[i+1])-x);
 const n=Math.round(tau/max(g)),step=tau/n;
 if(n<8||n>points.length||Math.abs(max(g)-step)>E)return null;
 const nearest=x=>Math.min(...points.map(v=>gap(v,x)));
 const base=Array.from({length:n},(_,i)=>i*step);
 const good=base.filter(x=>nearest(x)<=E);
 if(good.length!==n)return null;
 const excess=points.filter(v=>base.every(x=>gap(x,v)>E));
 const predict=base.some(x=>gap(x,edge.phase)<=E)?[]:[edge.phase];
 const fake=mod(edge.phase+step/3);
 const fakeEx=base.some(x=>gap(fake,x)<=E)?[]:[fake];
 const eq=(x,y)=>x.length===y.length&&x.every(a=>y.some(b=>gap(a,b)<=E))
                          &&y.every(a=>x.some(b=>gap(a,b)<=E));
 const regular=Array.from({length:points.length},(_,i)=>i*tau/points.length);
 return {n,stored:points.length,phase:edge.phase,normalDot:edge.normalDot,
         antipode:Math.abs(edge.phase-Math.PI)<=E,predictedAdded:predict.length,
         observedAdded:excess.length,same:eq(predict,excess),
         naive:eq(regular,points),wrongPhase:eq(fakeEx,excess),
         trimAnchorPresent:nearest(edge.phase)<=E,
         excessFromTrimPhase:excess.map(x=>gap(x,edge.phase))};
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
    const checks=points.map((a,i)=>test(a,c.rings[i]));
    bump('matchedRings',checks.length);
    bump('baseGridsLocated',checks.filter(Boolean).length);
    rows.push({file:h,code,face:c.face.id,r:c.s.r,checks});
   }
  }catch(e){bump(stage+'Failed');}
 }
}
console.log(JSON.stringify({coverage,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)},null,2));
