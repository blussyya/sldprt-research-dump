'use strict';

// On a finite plane or cylinder a coordinate extremum reaches a boundary edge.
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,input]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),{interval}=require(reader+'/src/brep/compare');
const W=new Map(),counts={},rows=[];
const TAU=2*Math.PI,T=1e-12;
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const q of JSON.parse(fs.readFileSync(input)).cases){
 if(!W.has(q.part))W.set(q.part,new Map());
 if(!W.get(q.part).has(q.partition))W.get(q.part).set(q.partition,new Set());
 W.get(q.part).get(q.partition).add(q.body);
}
const base=c=>c?.type==='trimmed'?base(c.basis):c;
function extent(extents,v){
 if(!v||!v.every(Number.isFinite))return false;
 for(let j=0;j<3;j++){
  extents[0][j]=Math.min(extents[0][j],v[j]);
  extents[1][j]=Math.max(extents[1][j],v[j]);
 }
 return true;
}
function exactBodyBox(M,faceList){
 if(!faceList.length)return {why:'noFaces'};
 if(faceList.some(f=>!['plane','cylinder'].includes(f.surface?.type)))return {why:'otherSurfaces'};
 const edges=new Set(),counts={line:0,circle:0,ellipse:0};
 for(const f of faceList){
  if(!f.loops.length)return {why:'missingLoop'};
  for(const lp of f.loops)for(const q of lp.coedges)edges.add(q.edge);
 }
 let ext=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]],vert=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];
 for(const id of edges){
  const edge=M.edges.get(id);
  const curve=base(edge?.curve);
  if(!edge||!curve)return {why:'missingCurve'};
  for(const k of edge.v??[]){
   const x=M.vertices.get(k)?.p;
   if(!extent(ext,x)||!extent(vert,x))return {why:'missingVertex'};
  }
  if(curve.type==='line'){
   if(edge.v?.length!==2)return {why:'lineWithoutEndpoints'};
   counts.line++;
   continue;
  }
  if(!['circle','ellipse'].includes(curve.type))return {why:'otherBoundaryCurve'};
  const A=interval(edge,M.vertices);
  if(!A||!Number.isFinite(A.t0)||!Number.isFinite(A.t1)||A.t1-A.t0<=0||A.t1-A.t0>TAU+T)
   return {why:'unboundedCurve'};
  const c=A.c;
  if(!c.c)return {why:'missingConicCentre'};
  const u=G.sub(G.curvePoint(c,0),c.c),v=G.sub(G.curvePoint(c,Math.PI/2),c.c);
  if(!extent(ext,G.curvePoint(c,A.t0))||!extent(ext,G.curvePoint(c,A.t1)))return {why:'nonfiniteCurve'};
  for(let j=0;j<3;j++){
   if(Math.hypot(u[j],v[j])<T)continue;
   const r0=Math.atan2(v[j],u[j]);
   for(const r of [r0,r0+Math.PI]){
    const phase=r+TAU*Math.ceil((A.t0-r)/TAU);
    if(phase>=A.t0-T&&phase<=A.t1+T&&!extent(ext,G.curvePoint(c,phase)))return {why:'nonfiniteCurve'};
   }
  }
  counts[curve.type]++;
 }
 const diagon=G.dist(...ext),vertex=G.dist(...vert);
 if(!(diagon>0)||!Number.isFinite(diagon))return {why:'emptyBox'};
 return {extent:ext,diagonalMetres:diagon,vertexDiagonalMetres:Number.isFinite(vertex)?vertex:null,edges:counts};
}

for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!file.toLowerCase().endsWith('.sldprt'))continue;
 const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8),L=W.get(h);
 if(!L)continue;
 W.delete(h);
 const S=P.streams(raw);
 for(const [name,bodies]of L){
  const bytes=S[name]??S[name.split('/').at(-1)];
  const found=bytes&&P.sections(bytes,0).out.find(q=>q.kind==='partition');
  if(!found){add('noNativePartition');continue;}
  const n=XT.parse(Buffer.from(found.body),true);
  if(n.error){add('nativeParseError');continue;}
  const M=build(n),B=new Map();
  for(const f of M.faces){
   if(!B.has(f.body))B.set(f.body,[]);
   B.get(f.body).push(f);
  }
  let all=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];
  let complete=B.size>0&&!B.has(undefined)&&!B.has(null);
  const results=new Map();
  for(const [k,ff]of B){
   const q=exactBodyBox(M,ff);
   results.set(k,q);
   if(!q.extent){complete=false;continue;}
   extent(all,q.extent[0]);extent(all,q.extent[1]);
  }
  for(const id of bodies){
   const result=results.get(id)??{why:'unknownBody'};
   if(result.why)add(result.why);else add('exactNativeBodyBox');
   if(complete)add('exactNativeUnionBox');
   rows.push({h,partition:name,body:id,why:result.why,bodyDiagonalMetres:result.diagonalMetres??null,
              vertexDiagonalMetres:result.vertexDiagonalMetres??null,
              unionDiagonalMetres:complete?G.dist(...all):null,edges:result.edges??null});
  }
 }
}
if(W.size)throw Error('missing scoped parts');
console.log(JSON.stringify({counts,rows},null,1));
