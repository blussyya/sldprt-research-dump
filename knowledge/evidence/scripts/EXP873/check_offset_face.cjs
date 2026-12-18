'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_offset_face.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
let raw;
search: for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 if(!fs.existsSync(dir))continue;
 for(const path of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(path))continue;
  const data=fs.readFileSync(p.join(dir,path));
  if(createHash('sha256').update(data).digest('hex')===A.file){raw=data;break search;}
 }
}
assert(raw);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const S=P.streams(raw),name=ix.streams[A.stream].name,b=S[name];
const alternate=ix.spans.flatMap(([a,b,t,i,off])=>i!==A.stream?[]:t==='deflate'?
 [[0,z.inflateRawSync(raw.subarray(a,b))]]:t==='stream'||t==='miniStream'?[[off,raw.subarray(a,b)]]:[]);
assert(b.equals(Buffer.concat(alternate.sort((a,b)=>a[0]-b[0]).map(q=>q[1]))));
const F=P.sections(b,A.start).out[0];assert.equal(F.kind,'plain');
const T=1e-9,ANG=1e-12;
function face(M,f){
 assert.equal(f.surface.type,'plane');assert.equal(f.loops.length,1);
 const L=f.loops[0].coedges.map(c=>{
  const e=M.edges.get(c.edge),W=edgePath(e,M.vertices),C=e.curve;
  assert(['line','ellipse'].includes(C.type));
  return {id:e.id,type:C.type,points:[0,.25,.5,.75,1].map(t=>G.curvePoint(W.c,W.t0+t*(W.t1-W.t0))),
          c:C.c,n:C.n,x:C.x,r1:C.r1,r2:C.r2,span:Math.abs(W.t1-W.t0)};
 });
 assert.equal(L.length,8);assert.equal(L.filter(q=>q.type==='ellipse').length,2);
 return {face:f.id,n:f.surface.n,p:f.surface.p,sense:f.sameSense,loop:L};
}
const q0=X.parse(F.body,true);assert(!q0.error);assert.deepEqual(topology(q0).errors,[]);
const M0=build(q0);assert.equal(M0.faces.length,1);const source=face(M0,M0.faces[0]);
assert(source.sense);
function pair(a,b,U){
 if(a.type!==b.type)return null;
 const Q=a.points.map(v=>G.add(v,U));
 const point=Math.min(Math.max(...Q.map((x,j)=>G.dist(x,b.points[j]))),
                      Math.max(...Q.map((x,j)=>G.dist(x,b.points[4-j]))));
 if(a.type==='line')return [point,0,0];
 if([G.dot(a.n,b.n),G.dot(a.x,b.x)].some(x=>Math.abs(Math.abs(x)-1)>ANG))return null;
 return [Math.max(point,G.dist(G.add(a.c,U),b.c)),Math.max(Math.abs(a.r1-b.r1),Math.abs(a.r2-b.r2)),Math.abs(a.span-b.span)];
}
function compare(old,later,offset){
 assert(Math.abs(Math.abs(G.dot(old.n,later.n))-1)<ANG);
 const U=G.mul(old.n,offset),C=old.loop,D=later.loop,rank=[];
 for(const sign of [-1,1])for(let i=0;i<C.length;i++){
  const v=C.map((e,j)=>pair(e,D[(i+sign*j+C.length)%C.length],U));
  if(v.some(e=>!e))continue;
  const max=[0,1,2].map(k=>Math.max(...v.map(e=>e[k])));
  rank.push({max,map:C.map((e,j)=>[e.id,D[(i+sign*j+C.length)%C.length].id]),sign});
 }
 assert(rank.length);
 return rank.sort((x,y)=>Math.max(...x.max.slice(0,2))-Math.max(...y.max.slice(0,2)))[0];
}
const checked=[];
function collect(x,id){
 const N=new Map(x.nodes.map(q=>[q.index,q])),atoms=new Map(),owners=new Map();
 for(const q of x.nodes.filter(n=>n.type===81)){
  const label=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(label))continue;
  const O=N.get(q.values.owner);if(O?.type!==12)continue;
  const w=q.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  assert.equal(w.length,1);
  (label==='ATOM_ID_2001'?atoms:owners).set(O.index,w[0]);
 }
 const hits=[...atoms].filter(([k,a])=>a===A.atom&&owners.get(k)===A.owner);
 if(!hits.length)return;
 assert.equal(hits.length,1);assert.deepEqual(topology(x).errors,[]);
 const M=build(x),F=M.faces.filter(v=>v.body===hits[0][0]);assert.equal(F.length,1);
 const later=face(M,F[0]),d=A.offsetMetres,checkedShift=G.dot(G.sub(later.p,source.p),source.n);
 const same=compare(source,later,d),zero=compare(source,later,0),wrong=compare(source,later,-d),plus=compare(source,later,d+1e-6);
 assert(Math.abs(checkedShift-d)<T&&same.max[0]<T&&same.max[1]<T&&same.max[2]<ANG);
 assert(zero.max[0]>T&&wrong.max[0]>T&&plus.max[0]>T);
 checked.push({id,face:later.face,planeShift:checkedShift,positionError:same.max[0],radiiError:same.max[1],
               spanError:same.max[2],edgePairs:same.map,noOffset:zero.max[0],oppositeOffset:wrong.max[0],
               wrongDistance:plus.max[0]});
}
const N=P.sections(S[name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
for(const [i,s] of N.entries()){
 if(s.kind!=='partition')continue;
 const bytes=Buffer.from(s.body),x=X.parse(bytes,true);assert(!x.error);
 collect(x,'final:'+i);
 if(N[i+1]?.kind!=='deltas')continue;
 const r=delta(Buffer.from(N[i+1].body),{bytes,parsed:x},X,(g,live)=>collect({...x,nodes:[...live.values()]},g.id));
 assert(!r.error&&!Object.keys(r.mismatch??{}).length);
}
assert.deepEqual(checked.map(q=>q.id),[405,450,1141,1163,1185,1207,1208]);
console.log(JSON.stringify({archive:A,frameBytes:A.end-A.start,expandedBytes:F.body.length,checked}));
