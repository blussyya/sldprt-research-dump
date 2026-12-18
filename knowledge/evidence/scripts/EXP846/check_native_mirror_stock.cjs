'use strict';

// EXP-846. Reflect the saved stock geometry using the archive's plane.

const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [file,reader,archive]=process.argv.slice(2).map(s=>path.resolve(s));
const Q=JSON.parse(fs.readFileSync(archive,'utf8'));
const P=require(path.join(reader,'src/parasolid/partition'));
const XT=require(path.join(reader,'src/parasolid/xt'));
const {topology}=require(path.join(reader,'src/parasolid/topology'));
const {build}=require(path.join(reader,'src/brep/native'));
const G=require(path.join(reader,'src/geom/eval'));
const {edgePath}=require(path.join(reader,'src/brep/volume'));
const raw=fs.readFileSync(file),hash=createHash('sha256').update(raw).digest('hex'),all=P.streams(raw);
assert.equal(hash,Q.file);
const {dot,sub,mul,dist}=G,T=1e-9;
const reflect=(v,origin=Q.origin,normal=Q.normal)=>sub(v,mul(normal,2*dot(sub(v,origin),normal)));
const direction=(v)=>sub(v,mul(Q.normal,2*dot(v,Q.normal)));
const canonical=v=>v.map((x,i)=>i===2?2*Q.origin[i]-x:x);
const intBits=(x,y)=>Object.is(x,y);
const exact=(x,y)=>x.length===y.length&&x.every((v,i)=>intBits(v,y[i]));

function read(key){
 const stream=Object.keys(all).filter(s=>s.endsWith('/Config-0-'+key));
 assert.equal(stream.length,1);
 const R=P.sections(all[stream[0]],0).out.filter(s=>s.kind==='partition');
 assert.equal(R.length,1);
 const X=XT.parse(R[0].body,true);
 assert(!X.error);
 assert.deepEqual(topology(X).errors,[]);
 const N=new Map(X.nodes.map(n=>[n.index,n])),M=build(X),names=new Map(),roles={};
 for(const q of X.nodes.filter(n=>n.type===81)){
  const tag=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  const n=N.get(q.values.owner),F=q.values.fields.map(i=>Array.from(N.get(i)?.values?.values??[]));
  if(n?.type===12&&['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(tag)){
   assert.equal(F[1].length,1);
   roles[tag]=F[1][0];
  }
  if(n?.type===14&&tag==='FACE_ID_2001'){
   const id=n.values.node_id;
   if(!names.has(id))names.set(id,[]);
   const row=F[2];assert.deepEqual(row.slice(0,2),[55,Q.owner]);
   names.get(id).push(JSON.stringify(row));
  }
 }
 for(const a of names.values())a.sort();
 return {M,roles,names};
}

const stock=read('StockBodies'),part=read('Partition');
assert.deepEqual(stock.roles,{ATOM_ID_2001:121,LAST_BODY_MODIFYING_FEATURE_ID:2326});
assert.deepEqual(part.roles,{ATOM_ID_2001:101,LAST_BODY_MODIFYING_FEATURE_ID:36});
let max=0,bits=0,vectorMax=0;const controls={identity:0,zeroPlane:0,translationOnly:0};
const V=stock.M.vertices,W=part.M.vertices;
assert.equal(V.size,270);assert.equal(W.size,270);
for(const [j,v] of V){
 const w=W.get(j).p;
 const gap=dist(reflect(v.p),w);
 vectorMax=Math.max(vectorMax,gap);
 const x=canonical(v.p);
 max=Math.max(max,dist(x,w));bits+=exact(x,w);
 controls.identity+=dist(v.p,w)<T;
 controls.zeroPlane+=dist(reflect(v.p,[0,0,0]),w)<T;
 controls.translationOnly+=dist([v.p[0],v.p[1],v.p[2]+2*Q.origin[2]],w)<T;
}
assert.equal(bits,270);assert.equal(max,0);assert(vectorMax<2e-17);
assert.deepEqual(controls,{identity:0,zeroPlane:0,translationOnly:2});

const before=new Map(stock.M.faces.map(f=>[f.id,f])),after=new Map(part.M.faces.map(f=>[f.id,f]));
assert.equal(before.size,172);assert.equal(after.size,172);
const support={},faces={topologyLoops:0,reversedOnly:0,coedges:0,namedRows:0,exactNames:0,maxOrigins:0,
 analyticDirectionMax:0,bsplineControls:0,maxControls:0,minWrongControlOrder:Infinity};
const directionDistance=(a,b)=>dist(direction(a),b);
const coedges=(loop)=>loop.coedges.map(c=>[c.edge,c.sense]);
const cy=(a,b)=>a.length===b.length&&a.some((_,i)=>a.every((r,j)=>r[0]===b[(i+j)%a.length][0]&&r[1]===b[(i+j)%a.length][1]));
for(const [key,x] of before){
 const y=after.get(key),A=x.surface,B=y.surface;
 assert.equal(A.type,B.type);
 assert.equal(x.loops.length,y.loops.length);
 const names=stock.names.get(key);
 faces.namedRows+=names.length;
 assert.deepEqual(names,part.names.get(key));
 faces.exactNames+=names.length;
 for(const loop of x.loops){
  const a=coedges(loop),rev=a.slice().reverse().map(([i,s])=>[i,!s]);
  assert.equal(y.loops.filter(t=>cy(rev,coedges(t))).length,1);
  assert.equal(y.loops.filter(t=>cy(a,coedges(t))).length,0);
  faces.topologyLoops++;faces.reversedOnly++;faces.coedges+=a.length;
 }
 support[A.type]=(support[A.type]??0)+1;
 if(A.type!=='bspline'){
  const k=A.type==='plane'?'n':'a';
  assert(x.sameSense===y.sameSense&&A.r===B.r&&A.angle===B.angle);
  faces.maxOrigins=Math.max(faces.maxOrigins,dist(reflect(A.p),B.p));
  faces.analyticDirectionMax=Math.max(faces.analyticDirectionMax,directionDistance(A[k],B[k]),directionDistance(A.x,B.x));
 }else{
  assert.notEqual(x.sameSense,y.sameSense);
  assert.deepEqual([A.du,A.dv,A.ku,A.kv,A.weights],[B.du,B.dv,B.ku,B.kv,B.weights]);
  assert.equal(A.ctrl.length,B.ctrl.length);
  function residual(fu,fv){
   let gap=0;
   for(const [u,row] of A.ctrl.entries()){
    const j=fu?A.ctrl.length-1-u:u;
    assert.equal(row.length,B.ctrl[j].length);
    for(const [v,q] of row.entries()){
     gap=Math.max(gap,dist(reflect(q),B.ctrl[j][fv?row.length-1-v:v]));
    }
   }
   return gap;
  }
  faces.bsplineControls+=A.ctrl.reduce((n,r)=>n+r.length,0);
  faces.maxControls=Math.max(faces.maxControls,residual(false,false));
  faces.minWrongControlOrder=Math.min(faces.minWrongControlOrder,residual(true,false),
    residual(false,true),residual(true,true));
 }
}
assert.deepEqual(support,{plane:94,cylinder:58,cone:16,bspline:4});
assert.equal(faces.exactNames,186);assert.equal(faces.reversedOnly,209);assert.equal(faces.coedges,906);
assert(faces.maxOrigins<3e-17&&faces.analyticDirectionMax<5e-16);
assert(faces.maxControls<2e-17&&faces.minWrongControlOrder>1e-3);

const E=stock.M.edges,F=part.M.edges,edges={};
assert.equal(E.size,453);assert.equal(F.size,453);
for(const [id,e] of E){
 const f=F.get(id),kind=e.curve.type;
 assert.equal(kind,f.curve.type);
 assert.deepEqual(e.v,f.v);
 const q=edges[kind]??(edges[kind]={total:0,measured:0,unchecked:0,within1nm:0,max:0});
 q.total++;
 const a=kind==='trimmed'?e.curve.basis:e.curve,b=kind==='trimmed'?f.curve.basis:f.curve;
 if(!a||!b||a.type==='intersection'||b.type==='intersection'){
  q.unchecked++;continue;
 }
 const r=edgePath(e,V),s=edgePath(f,W);
 if(![r.t0,r.t1,s.t0,s.t1].every(Number.isFinite)){q.unchecked++;continue;}
 const d=Math.max(...Array.from({length:17},(_,j)=>{
  const t=j/16;
  const v=G.curvePoint(r.c,r.t0+(r.t1-r.t0)*t),w=G.curvePoint(s.c,s.t0+(s.t1-s.t0)*t);
  return v&&w?dist(reflect(v),w):Infinity;
 }));
 if(!Number.isFinite(d)){q.unchecked++;continue;}
 q.measured++;q.max=Math.max(q.max,d);q.within1nm+=d<=T;
}
for(const k of ['line','circle','ellipse'])assert.equal(edges[k].total,edges[k].within1nm);
assert.equal(edges.intersection.unchecked,38);
assert.equal(edges.trimmed.total,42);
assert.equal(edges.trimmed.within1nm,20);
assert.equal(edges.trimmed.unchecked,4);
console.log(JSON.stringify({file:Q.file,stock:stock.roles,part:part.roles,
  vertices:{count:V.size,max,bits,vectorMax,controls},support,faces,edges}));
