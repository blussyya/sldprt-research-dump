'use strict';

// EXP-924. Predict both trim endpoints from the archived radius and an earlier finite line.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_variable_fillets.py'),root,maps]));
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,R.file+'.json.gz'))));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,ANGLE=1e-10,W=new Map();

function originalBytes(){
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const name of fs.readdirSync(dir,{recursive:true}).sort()){
   if(!name.toLowerCase().endsWith('.sldprt'))continue;
   const b=fs.readFileSync(p.join(dir,name));
   if(createHash('sha256').update(b).digest('hex')===R.file)return b;
  }
 }
 throw Error('missing fixture');
}

function scope(X,id){
 const N=new Map(X.nodes.map(n=>[n.index,n])),modifiers=new Map(),atoms=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const owner=n.values.owner;
  if(N.get(owner)?.name!=='BODY')continue;
  const value=n.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(value.length===1)(key==='ATOM_ID_2001'?atoms:modifiers).set(owner,value[0]);
 }
 const [body]=[...atoms].filter(([i,v])=>v===105&&modifiers.has(i)).map(([i])=>i);
 if(!body)throw Error('missing exact body atom');
 assert.deepEqual(topology(X).errors,[]);
 const M=build(X),F=M.faces.filter(x=>x.body===body),ids=new Set(),refs=new Map();
 for(const x of F)for(const L of x.loops)for(const e of L.coedges){
  ids.add(e.edge);
  if(!refs.has(e.edge))refs.set(e.edge,[]);
  refs.get(e.edge).push(x);
 }
 const edges=[...ids].map(i=>M.edges.get(i));
 const verts=new Map([...new Set(edges.flatMap(x=>x.v??[]))].filter(Boolean).map(i=>[i,M.vertices.get(i).p]));
 W.set(id,{body,modifier:modifiers.get(body),M,edges,refs,verts});
}

const part=P.sections(P.streams(originalBytes())[ix.streams[R.stream].name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
for(const [i,q] of part.entries()){
 if(q.kind!=='partition'||part[i+1]?.kind!=='deltas')continue;
 const b=Buffer.from(q.body),base=XT.parse(b,true);
 assert(!base.error);
 const proof=delta(Buffer.from(part[i+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
  if(![13861,13909,13994,14100].includes(g.id))return;
  if(g.id===13861)assert.equal(g.to,13909);
  scope({...base,nodes:[...live.values()]},g.id);
 });
 assert(!proof.error&&!Object.keys(proof.mismatch??{}).length);
}

const B=W.get(13909),A=W.get(13861);
assert.equal(A.body,B.body);assert.equal(A.modifier,R.owner);assert.equal(B.modifier,129);
const radiusChoices=(B,C,r)=>[...B.verts].filter(([,v])=>Math.abs(G.dist(C,v)-r*Math.SQRT2)<=T);
const difference=(a,b)=>Math.abs(a-b);
const cases=[];
for(const q of R.rows){
 const {radius:r,centre:C}=q,Corners=radiusChoices(B,C,r);
 assert.equal(Corners.length,1);
 const [oldId,O]=Corners[0],badRadius=radiusChoices(B,C,r+1e-6).length;
 assert.equal(badRadius,0);
 const priorAlternatives=[13994,14100].map(i=>radiusChoices(W.get(i),C,r).length);
 const rays=[];
 for(const e of B.edges){
  if(e.curve.type!=='line'||!e.v?.every(Boolean)||!e.v.includes(oldId))continue;
  const N=B.verts.get(e.v.find(k=>k!==oldId)),dist=G.dist(O,N);
  if(dist<=r+T)continue;
  const X=G.add(O,G.mul(G.sub(N,O),r/dist));
  if(difference(G.dist(C,X),r)<=T)rays.push({edge:e.id,point:X});
 }
 assert(rays.length===1||rays.length===2);
 const first=rays[0].point,second=G.sub(G.add(O,C),first),X=[first,second];
 if(rays[1])assert(G.dist(rays[1].point,second)<=T);
 const S=X.map(p=>[...A.verts].filter(([,v])=>G.dist(v,p)<=T));
 assert(S.every(v=>v.length===1));
 const [i,j]=S.map(v=>v[0][0]),edges=A.edges.filter(e=>e.v?.includes(i)&&e.v?.includes(j));
 assert.equal(edges.length,1);
 const [e]=edges;let c=e.curve;
 while(c.type==='trimmed')c=c.basis;
 const U=G.sub(first,C),V=G.sub(second,C);
 const orthogonality=Math.abs(G.dot(U,V)/(r*r));
 assert(orthogonality<ANGLE);
 let arc;
 if(c.type==='circle'||c.type==='bspline'){
  const along=edgePath(e,A.M.vertices);
  const points=[0,.125,.25,.5,.75,.875,1].map(t=>G.curvePoint(along.c,along.t0+(along.t1-along.t0)*t));
  const sampleError=Math.max(...points.map(p=>difference(G.dist(p,C),r)));
  assert(sampleError<=T);
  arc={type:c.type,samples:points.length,maxMetres:sampleError,
       centreError:c.type==='circle'?G.dist(C,c.c):null,radiusBits:c.type==='circle'?Object.is(r,c.r):null};
  if(arc.type==='circle')assert(arc.centreError<=T&&arc.radiusBits);
 }else{
  assert.equal(c.type,'intersection');
  const fit=[.125,.25,.5,.75,.875].map(t=>{
   const a=t*Math.PI/2,Q=G.add(C,G.add(G.mul(U,Math.cos(a)),G.mul(V,Math.sin(a))));
   return c.surfaces.map(s=>Math.abs(G.surfaceDistance(s,Q).d));
  });
  arc={type:c.type,supports:c.surfaces.map(x=>x.type),predictorSupportMax:fit[0].map((_,i)=>Math.max(...fit.map(x=>x[i])))};
  assert(arc.predictorSupportMax.every(value=>value<=T));
 }
 const {centre,radius,...offsets}=q;
 cases.push({oldVertex:oldId,beforeLines:rays.map(x=>x.edge),predictedPair:[i,j],
                  maximumEndpointError:Math.max(...S.map((y,i)=>G.dist(y[0][1],X[i]))),
                  trim:e.id,orthogonality,trimsOf:A.refs.get(e.id).map(f=>f.id),priorAlternatives,
                  wrongRadius:badRadius,arc,...offsets});
}
assert.equal(new Set(cases.map(x=>x.oldVertex)).size,10);
assert.equal(new Set(cases.map(x=>x.trim)).size,10);
console.log(JSON.stringify({file:R.file,stream:R.stream,owner:R.owner,state:13861,prior:13909,cases},null,2));
