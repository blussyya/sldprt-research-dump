'use strict';

const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,root]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition');
const H=require(reader+'/src/container/history');
const {build}=require(reader+'/src/brep/native');
const {parseSLDPRT}=require(reader+'/src/display');
const G=require(reader+'/src/geom/eval');
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const {sub,cross,dot,norm}=G;
const assert=require('node:assert/strict');
const sha=b=>createHash('sha256').update(b).digest('hex');
const eq=(a,b)=>a.join(',')===b.join(',');
const tol=2e-8;
function matchTriangles(faces,triangles){
 const out=[];let unknown=0,ambiguous=0,flat=0;
 for(const t of triangles){
  if(norm(cross(sub(t[1],t[0]),sub(t[2],t[0])))<=1e-18){flat++;continue;}
  const hits=faces.filter(f=>{
   if(f.surface.type==='plane')return t.every(p=>Math.abs(dot(sub(p,f.surface.p),f.surface.n))<=tol);
   return t.every(p=>Math.abs(norm(cross(sub(p,f.surface.p),f.surface.a))-f.surface.r)<=tol);
  });
  if(hits.length!==1){unknown+=Number(hits.length===0);ambiguous+=Number(hits.length>1);continue;}
  const id=hits[0].id;
  if(out.at(-1)?.id===id)out.at(-1).triangles++;
  else out.push({id,triangles:1});
 }
 return {runs:out,unknown,ambiguous,flat};
}
function predictions(F,known){
 const caps=F.filter(f=>f.loops.length>1), cy=F.filter(f=>f.surface.type==='cylinder');
 const sides=F.filter(f=>f.loops.length===1&&f.surface.type==='plane');
 const variants={
  native:F, reverse:[...F].reverse(), nativeLastSwap:[...F.slice(0,-2),F.at(-1),F.at(-2)],
  idsDesc:[...F].sort((a,b)=>b.id-a.id),
  sidesCapsHole:[...sides,...caps,...cy],
  sidesSwappedCapsHole:[...sides,...caps.slice().reverse(),...cy],
  holeSidesCaps:[...cy,...sides,...caps],
  holeSidesSwappedCaps:[...cy,...sides,...caps.slice().reverse()],
  sidesHoleCaps:[...sides,...cy,...caps],
  sidesHoleSwappedCaps:[...sides,...cy,...caps.slice().reverse()]
 };
 return Object.fromEntries(Object.entries(variants).map(([k,V])=>[k,V.map(x=>x.id).filter(id=>known.has(id))]));
}
function check(file,ref){
 const all=P.streams(file,codec);
 const hist=H.saved(Object.keys(all),key=>all[key]);
 const code=hist.version??hist.history.at(-1)?.version??0;
 const src=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const pick=P.extractPrimary(file,src,codec), parsed=P.assemble(src,pick.name,codec,{}).parsed, model=build(parsed);
 const faces=model.faces, planes=faces.filter(f=>f.surface.type==='plane'), cylinders=faces.filter(f=>f.surface.type==='cylinder');
 if(model.bodies.length!==1||planes.length!==6||cylinders.length<1||faces.length!==6+cylinders.length)return null;
 const caps=planes.filter(f=>f.loops.length===cylinders.length+1);
 if(caps.length!==2||planes.some(f=>!caps.includes(f)&&f.loops.length!==1))return null;
 if(caps.some(f=>{
  const qualifies=l=>l.coedges.length===1&&model.edges.get(l.coedges[0].edge)?.curve?.type==='circle';
  return f.loops.filter(qualifies).length!==cylinders.length||f.loops.filter(l=>l.coedges.length===4).length!==1;
 }))return null;
 const N=new Map(parsed.nodes.map(n=>[n.index,n]));
 const shells=model.bodies[0].regions.filter(r=>r.type==='solid').flatMap(r=>r.shells).filter(s=>s.faces.length);
 assert.equal(shells.length,1);
 const shell=N.get(shells[0].index);
 assert(shell?.values.face);
 const walk=[],seenFaces=new Set();
 let at=shell.values.face;
 while(at){
  const q=N.get(at);
  assert(q?.type===14&&!seenFaces.has(at));
  seenFaces.add(at);
  walk.push(q.values.node_id);
  at=q.values.next;
 }
 assert.equal(walk.length,faces.length);
 assert(walk.every(id=>faces.some(f=>f.id===id)));
 const count=ref.length>=84?ref.readUInt32LE(80):-1;
 if(!(count>0&&count<20000&&ref.length===84+50*count))return null;
 const stl=[];
 for(let i=0;i<count;i++)stl.push(Array.from({length:3},(_,j)=>
   Array.from({length:3},(_,k)=>ref.readFloatLE(84+50*i+12+12*j+4*k)/1000)));
 const d=parseSLDPRT(file,codec.inflateRaw,codec.inflate);
 const tri=d.faces.flatMap(f=>{
  const a=[];
  for(let i=0;i<f.triangleIndices.length;i+=3)a.push(Array.from(f.triangleIndices.slice(i,i+3),j=>Array.from(f.vertices.slice(3*j,3*j+3))));
  return a;
 });
 const cmp=t=>{
  const observed=matchTriangles(faces,t);
  const ids=observed.runs.map(q=>q.id);
  const present=new Set(ids);
  const P=predictions(faces,present);
  P.shellNext=walk.filter(id=>present.has(id));
  return {...observed,missing:faces.filter(f=>!ids.includes(f.id)).map(f=>f.id),
          rules:Object.fromEntries(Object.entries(P).map(([k,v])=>[k,eq(v,ids)]))};
 };
 return {hash:sha(file),code,cylinderCount:cylinders.length,
         native:faces.map(f=>[f.id,f.surface.type,f.loops.map(l=>l.coedges.length),f.sameSense]),
         linkedNative:walk,
         stl:cmp(stl),display:cmp(tri)};
}
const seen=new Set(),results=[];
let readErrors=0;
for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n))continue;
 const f=path.join(root,n),d=path.dirname(f), want=path.parse(f).name.toLowerCase()+'.stl';
 const m=fs.readdirSync(d).find(q=>q.toLowerCase()===want);
 if(!m)continue;
 const file=fs.readFileSync(f),ref=fs.readFileSync(path.join(d,m)),id=sha(file)+sha(ref);
 if(seen.has(id))continue;seen.add(id);
 try{const a=check(file,ref);if(a)results.push(a);}
 catch{readErrors++;}
}
console.log(JSON.stringify({pairs:seen.size,readErrors,rows:results.sort((a,b)=>a.hash.localeCompare(b.hash))},null,1));
