'use strict';

// EXP-942. Grow strips from their measured seeds without using measured lengths.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto'),assert=require('node:assert/strict');
const [reader,...files]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),D=require(p.join(reader,'src/display')),G=require(p.join(reader,'src/geom/eval'));
const U=68,V=34,mod=(n,m)=>(n%m+m)%m;
const key=(u,v)=>v===0?'S':v===V?'N':mod(u,U)+':'+v;
const pole=x=>x==='S'||x==='N';
const triKey=cv=>cv.slice().sort().join('|'),edgeKey=(a,b)=>[a,b].sort().join('|');

function chart(rising){
 const tris=[],edges=new Map();
 const add=q=>{
  const j=tris.length;tris.push(q);
  for(let n=0;n<3;n++){
   const k=edgeKey(q[n],q[(n+1)%3]);if(!edges.has(k))edges.set(k,[]);
   edges.get(k).push(j);
  }
 };
 for(let u=0;u<U;u++){
  add([key(u,0),key(u,1),key(u+1,1)]);
  for(let v=1;v<V-1;v++){
   const a=key(u,v),b=key(u+1,v),c=key(u+1,v+1),d=key(u,v+1);
   if(rising){add([a,b,c]);add([a,c,d]);}else{add([a,b,d]);add([b,c,d]);}
  }
  add([key(u,V),key(u,V-1),key(u+1,V-1)]);
 }
 assert([...edges.values()].every(v=>v.length===2));
 return {tris,edges,index:new Map(tris.map((x,i)=>[triKey(x),i]))};
}

function grow(seed,used,g,stop){
 const v=seed.slice(),j=g.index.get(triKey(seed));
 if(j===undefined||used.has(j))return {v:[],ids:[]};
 const ids=[j],inThis=new Set(ids);
 if(stop==='both'&&pole(v[1]))return {v,ids};
 for(;;){
  if(stop!=='none'&&pole(v.at(-1)))break;
  const q=g.edges.get(edgeKey(v.at(-2),v.at(-1))).find(k=>!inThis.has(k)&&!used.has(k));
  if(q===undefined)break;
  v.push(g.tris[q].find(x=>x!==v.at(-1)&&x!==v.at(-2)));
  ids.push(q);inThis.add(q);
 }
 return {v,ids};
}

function replay(seeds,g,reverse,stop){
 const used=new Set(),res=[];
 const order=Array.from(seeds,(k,i)=>i);
 if(reverse)order.reverse();
 for(const i of order){
  const R=grow(seeds[i],used,g,stop);
  res[i]=R.v;
  for(const k of R.ids){
   assert(!used.has(k));
   used.add(k);
  }
 }
 return {runs:res,covered:used.size};
}

function compare(pred,observed,positions,triangles){
 let matches=0,lengths=0,positionsMatched=0,exact=0,offset=0;
 for(const [k,r] of pred.runs.entries()){
  const ref=observed[k];
  lengths+=r.length===ref.length;
  matches+=r.length===ref.length&&r.every((x,i)=>x===ref[i]);
  positionsMatched+=r.filter((x,i)=>x===ref[i]).length;
  for(let j=0;j<Math.max(0,ref.length-2);j++){
   const o=j%2,q=[r[j+o],r[j+1-o],r[j+2]];
   exact+=q.every((x,i)=>x!==undefined&&x===positions[triangles[offset+i]]);
   offset+=3;
  }
 }
 assert.equal(offset,triangles.length);
 return {matchStrips:matches,matchLengths:lengths,matchVertexRecords:positionsMatched,matchOrderedTriples:exact,
  predictedTriangleCoverage:pred.covered};
}

const out=[];
let legacySeeds=null;
for(const [i,fn] of files.entries()){
 const raw=fs.readFileSync(fn),ss=P.streams(raw),pk=Object.keys(ss).filter(k=>/^((Contents\/)?Config-\d+-)?Partition$/i.test(k));
 assert.equal(pk.length,1);
 const ps=P.sections(Buffer.from(ss[pk[0]]),0).out.filter(x=>x.kind==='partition');
 assert.equal(ps.length,1);
 const b=XT.parse(Buffer.from(ps[0].body),true),m=build(b);
 const [f]=m.faces,s=f.surface;
 assert.equal(m.faces.length,1);assert.equal(s.type,'sphere');assert(!f.loops.length);
 const d=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 assert.equal(d.faces.length,1);
 const [F]=d.faces;
 const y=G.cross(s.a,s.x),xy=Array.from({length:F.vertexCount},(_,i)=>{
  const q=G.sub(F.vertices.slice(3*i,3*i+3),s.c??s.p),x=G.dot(q,s.x),t=G.dot(q,y),h=G.dot(q,s.a);
  const u=Math.atan2(t,x),v=Math.atan2(h,Math.hypot(x,t));
  const j=Math.round((v+Math.PI/2)*V/Math.PI),k=Math.round(u*U/(2*Math.PI));
  assert(Math.abs(v-(Math.PI*j/V-Math.PI/2))<1e-5);
  assert(j===0||j===V||Math.abs(u-2*Math.PI*k/U)<1e-5);
  return key(k,j);
 });
 const obs=[];let off=0;
 for(const n of F.stripLengths){obs.push(xy.slice(off,off+n));off+=n;}
 assert.equal(off,xy.length);
 const seeds=obs.map(r=>r.slice(0,3)),rising=i!==1;
 if(i===0)legacySeeds=seeds;
 const main=chart(rising),tests={};
 for(const [label,g,reverse,stop]of [
  ['reversePoleAndMiddle',main,true,'both'],['reverseFinalPoleOnly',main,true,'last'],
  ['reverseNoPoleStop',main,true,'none'],['emittedOrder',main,false,'both'],
  ['wrongDiagonal',chart(!rising),true,'both']
 ]){
  tests[label]=compare(replay(seeds,g,reverse,stop),obs,xy,F.triangleIndices);
 }
 if(i>1){
  tests.seedsFromFirstSave=compare(replay(legacySeeds,main,true,'both'),obs,xy,F.triangleIndices);
  const shift=x=>{if(pole(x))return x;const [u,v]=x.split(':').map(Number);return key(u+1,v);};
  tests.shiftedFirstSaveSeeds=compare(replay(legacySeeds.map(q=>q.map(shift)),main,true,'both'),obs,xy,F.triangleIndices);
 }
 if(i<2)assert(tests.reversePoleAndMiddle.matchOrderedTriples===F.triangleIndices.length/3&&
        tests.reversePoleAndMiddle.matchStrips===F.stripLengths.length);
 out.push({file:createHash('sha256').update(raw).digest('hex'),schema:b.header.schema,rising,
  observedStrips:obs.length,measuredSeeds:seeds.length,
  seedDigest:createHash('sha256').update(JSON.stringify(seeds)).digest('hex'),observedVertices:xy.length,
  observedTriangles:F.triangleIndices.length/3,tests});
}
console.log(JSON.stringify(out,null,2));
