'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [reader,root,prior]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),D=require(p.join(reader,'src/display')),
 G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native')),
 J=require(p.join(reader,'src/brep/display-join'));
const q=JSON.parse(fs.readFileSync(prior)).find(x=>x.file.startsWith('5265b0e7'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const f=fs.readdirSync(root,{recursive:true}).filter(n=>/\.sldprt$/i.test(n)).map(n=>p.join(root,n))
 .find(n=>hash(fs.readFileSync(n))===q.file);
assert(f);
const raw=fs.readFileSync(f),all=P.streams(raw,codec);
const streams=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
const chosen=P.extractPrimary(raw,streams,codec),native=P.assemble(streams,chosen.name,codec,{}),M=build(native.parsed);
const cylinder=M.faces.find(f=>f.id===q.face),plane=M.faces.find(f=>f.id===q.comparisons[0].face);
const C=cylinder.surface,Y=G.cross(C.a,C.x),tau=2*Math.PI,T=2e-8,n=46,gap=45;
const [lower,upper]=cylinder.loops.flatMap(l=>l.coedges).map(a=>M.edges.get(a.edge)).sort((a,b)=>
 G.dot(G.sub(a.curve.c,b.curve.c),C.a));
assert.equal(lower.id,q.edge);
const [outer]=plane.loops.flatMap(l=>l.coedges).filter(a=>a.edge!==lower.id).map(a=>M.edges.get(a.edge));
const faces=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate).faces;
function candidate(g,ends){
 const R=ends.map(e=>e.curve),keys=new Set(ends.map(e=>e.displayId));
 const supports=face=>{
  if(![...face.edgeAnnotations].some(r=>keys.has(r.id)))return false;
  for(let i=0;i<face.vertices.length;i+=3){
   const x=Array.from(face.vertices.slice(i,i+3)),d=J.residual(g.surface,x);
   if(!Number.isFinite(d)||Math.abs(d)>T)return false;
   const hits=R.filter(c=>{
    const v=G.sub(x,c.c);
    return Math.abs(G.dot(v,C.a))<=T&&Math.abs(G.norm(G.cross(v,C.a))-c.r)<=T;
   });
   if(hits.length!==1)return false;
  }
  return true;
 };
 const hits=faces.filter(supports);
 assert.equal(hits.length,1);
 return hits[0];
}
function point(c,j){
 const a=j*tau/n;
 return G.add(c.c,G.mul(G.add(G.mul(C.x,Math.cos(a)),G.mul(Y,Math.sin(a))),c.r));
}
function indices(rows,face){
 const R=rows.map((e,i)=>({
  edge:e.id,phaseRadians:Math.atan2(G.dot(e.curve.x,Y),G.dot(e.curve.x,C.x)),
  axisDot:G.dot(e.curve.n,C.a),radiusMetres:e.curve.r,
  seen:[],missing:[]
 }));
 const f=candidate(face,rows),addresses=[],err=[];
 for(let i=0;i<f.vertices.length;i+=3){
  const x=Array.from(f.vertices.slice(i,i+3));
  const r=rows.findIndex(e=>{
   const v=G.sub(x,e.curve.c);
   return Math.abs(G.dot(v,C.a))<=T&&Math.abs(G.norm(G.cross(v,C.a))-e.curve.r)<=T;
  });
  assert(r>=0);
  const v=G.sub(x,rows[r].curve.c),u=Math.atan2(G.dot(v,Y),G.dot(v,C.x)),h=u*n/tau,i0=Math.round(h);
  assert(Math.abs(h-i0)<1e-4);
  const j=(i0+n)%n;
  const calc=point(rows[r].curve,j);
  addresses.push([r,j]);err.push([G.dist(calc,x),calc.map(Math.fround).every((v,k)=>Object.is(v,x[k]))]);
  if(!R[r].seen.includes(j))R[r].seen.push(j);
 }
 for(const r of R){
  r.seen.sort((a,b)=>a-b);
  r.missing=Array.from({length:n},(_,i)=>i).filter(i=>!r.seen.includes(i));
 }
 return {offset:f.offset,addresses,rings:R,indices:Array.from(f.triangleIndices),lengths:f.stripLengths,
  maxPredictedPositionErrorMetres:Math.max(...err.map(x=>x[0])),float32BitExactRecords:err.filter(x=>x[1]).length};
}
function strip(kind,g){
 const mod=x=>(x+n)%n;
 if(kind==='cylinder'){
  const start=[[1,mod(g+2)],[1,mod(g+1)],[0,mod(g+1)],[1,g]];
  for(let step=1;step<=n-2;step++){
   const k=mod(g-step);
   start.push([0,k],[1,k]);
  }
  return [...start,[0,mod(g+1)]];
 }
 const start=[[1,mod(g-2)],[1,mod(g-1)],[0,mod(g-1)],[1,g]];
 for(let step=1;step<=n-2;step++){
  const k=mod(g+step);
  start.push([0,k],[1,k]);
 }
 return [...start,[0,mod(g-1)]];
}
function tris(A){
 const tri=[];
 for(let i=2;i<A.length;i++)tri.push((i%2===0?[i-2,i-1,i]:[i-1,i-2,i]).map(j=>A[j]).join('|'));
 return tri;
}
function test(kind,a){
 const exact=[],wrongGap=[],reverse=[];
 const cached=[];
 for(let i=0;i<a.indices.length;i+=3)cached.push(a.indices.slice(i,i+3).map(j=>a.addresses[j]).join('|'));
 const expected=strip(kind,gap);
 for(const [names,v] of [[exact,tris(expected)],[wrongGap,tris(strip(kind,(gap+1)%n))],[reverse,tris([...expected].reverse())]]){
  for(let i=0;i<cached.length;i++)if(cached[i]===v[i])names.push(i);
 }
 const total=cached.length;
 return {...a,addresses:undefined,indices:undefined,triangleCount:total,
  exactOrderedTriples:exact.length,shiftedGapTriples:wrongGap.length,reversedStripTriples:reverse.length};
}
const cyl=test('cylinder',indices([lower,upper],cylinder)),annulus=test('plane',indices([lower,outer],plane));
assert.equal(cyl.exactOrderedTriples,cyl.triangleCount);
assert.equal(annulus.exactOrderedTriples,annulus.triangleCount);
console.log(JSON.stringify({file:q.file,code:q.code,testedStationCount:n,omissionStation:gap,cylinder:cyl,annulus},null,2));
