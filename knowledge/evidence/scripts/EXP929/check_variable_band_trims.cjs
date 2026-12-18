'use strict';

// EXP-929. Check the twenty finite spline-band trims, including the two intersection charts.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP924/read_variable_fillets.py'),root,maps]));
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
const cases=[],geometry=[];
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
 geometry.push({label:q.name,r,C,O,U:G.unit(U),V:G.unit(V),trims:A.refs.get(e.id),e:e.id});
 const {centre,radius,...offsets}=q;
 cases.push({oldVertex:oldId,beforeLines:rays.map(x=>x.edge),predictedPair:[i,j],
                  maximumEndpointError:Math.max(...S.map((y,i)=>G.dist(y[0][1],X[i]))),
                  trim:e.id,orthogonality,trimsOf:A.refs.get(e.id).map(f=>f.id),priorAlternatives,
                  wrongRadius:badRadius,arc,...offsets});
}
assert.equal(new Set(cases.map(x=>x.oldVertex)).size,10);
assert.equal(new Set(cases.map(x=>x.trim)).size,10);
const archive=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP926/checked.json')));
assert.equal(archive.file,R.file);
const smooth=t=>t*t*(3-2*t);
const rows=[];
for(let i=0;i<10;i+=2){
 const Q=geometry[i],Z=geometry[i+1],old=archive.results[i/2];
 const [f]=Q.trims.filter(f=>f.surface.type==='bspline'&&Z.trims.some(v=>v.id===f.id));
 assert(f);
 const D=G.sub(Z.O,Q.O),L=G.norm(D),dir=G.unit(D),r0=Q.r,r1=Z.r;
 const [S]=B.refs.get(old.proof.edge).filter(f=>f.id===old.proof.sideFaces[0]);
 assert.equal(S.surface.type,'plane');
 const plane=S.surface,first=G.sub(Q.O,G.mul(Q.V,r0)),zeroOnV=Math.abs(G.dot(plane.n,G.sub(first,plane.p)))<=T;
 const U=zeroOnV?Q.U:Q.V,V=zeroOnV?Q.V:Q.U;
 const P0=G.sub(Q.O,G.mul(V,r0));
 assert(Math.abs(G.dot(plane.n,G.sub(P0,plane.p)))<=T);
 function radius(t){return r0+(r1-r0)*smooth(t);}
 function eval0(t,a){
  const r=radius(t),q0=G.add(Q.O,G.mul(D,t));
  return G.add(q0,G.mul(G.add(G.mul(U,Math.cos(a)-1),G.mul(V,Math.sin(a)-1)),r));
 }
 function inverse(P){
  const t=G.dot(G.sub(P,Q.O),dir)/L,r=radius(t),O=G.add(Q.O,G.mul(D,t));
  const C=G.sub(O,G.mul(G.add(U,V),r)),J=G.sub(P,C);
  return [t,Math.atan2(G.dot(J,V),G.dot(J,U))];
 }
 const ids=[...new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))],bounds=[];
 assert.equal(ids.length,4);
 for(const id of ids){
  const e=A.M.edges.get(id);let c=e.curve;
  while(c.type==='trimmed')c=c.basis;
  let points,chart=null;
  if(c.type==='intersection'){
   points=c.chart.map(h=>h.slice(0,3));
   assert(c.chart.every(h=>h.length===11));
   const [P]=c.surfaces.filter(v=>v.type==='plane');
   assert(P&&c.surfaces.some(v=>v.type==='bspline'));
   const normalAxis=Math.abs(G.dot(P.n,dir)),planeT=G.dot(P.n,G.sub(P.p,Q.O))/G.dot(P.n,D);
   assert(1-normalAxis<ANGLE&&(Math.abs(planeT)<ANGLE||Math.abs(planeT-1)<ANGLE));
   const [start,end]=[c.start.p,c.end.p];
   const endGap=Math.max(G.dist(start,points[0]),G.dist(end,points.at(-1)));
   assert(endGap<T);
   const angles=points.map(p=>inverse(p)[1]),span=angles.at(-1)-angles[0];
   assert(Math.abs(Math.abs(span)-Math.PI/2)<ANGLE);
   assert(angles.every((a,i)=>i===0||(a-angles[i-1])*span>0));
   const orient=Math.sign(span);
   const tangentError=Math.max(...c.chart.map((h,i)=>{
    const a=angles[i],expected=G.mul(G.add(G.mul(U,-Math.sin(a)),G.mul(V,Math.cos(a))),orient);
    return G.dist(expected,h.slice(7,10));
   }));
   assert(tangentError<ANGLE);
   const paramLength=Math.abs(c.chart.at(-1)[10]-c.chart[0][10]),geometricLength=radius(planeT)*Math.abs(span);
   const vsArcMetres=Math.abs(paramLength-geometricLength);
   assert(vsArcMetres>1e-6);
   chart={planeT,normalAxis,endGap,tangentError,vsArcMetres};
  }else{
   const E=edgePath(e,A.M.vertices);
   points=Array.from({length:9},(_,j)=>G.curvePoint(E.c,E.t0+(E.t1-E.t0)*j/8));
  }
  const uv=points.map(inverse);
  const errors=[0,1,0,Math.PI/2].map((w,j)=>Math.max(...uv.map(x=>Math.abs(x[j>>1]-w))));
  const field=errors.indexOf(Math.min(...errors)),V0=uv.map(p=>p[1-(field>>1)]);
  const limit=field>=2?1:Math.PI/2;
  const domainError=Math.max(Math.abs(Math.min(...V0)),Math.abs(Math.max(...V0)-limit));
  const worldError=Math.max(...points.map((p,j)=>G.dist(p,eval0(...uv[j]))));
  assert(errors[field]<ANGLE&&domainError<ANGLE&&worldError<T);
  bounds.push({edge:id,type:c.type,samples:points.length,side:field,wallError:errors[field],domainError,worldError,chart});
 }
 assert.equal(new Set(bounds.map(v=>v.side)).size,4);
 rows.push({edge:old.proof.edge,face:f.id,labels:[Q.label,Z.label],bounds});
}
assert.equal(new Set(rows.flatMap(x=>x.bounds.map(q=>q.edge))).size,20);
console.log(JSON.stringify({file:R.file,feature:R.owner,state:13861,prior:13909,rows},null,2));
