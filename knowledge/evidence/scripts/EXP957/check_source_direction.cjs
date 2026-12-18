'use strict';

// EXP-957. Predict the pattern direction from two archived face names.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));

const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');


function attributes(parsed){
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),bodies=new Map();
 for(const n of N.values()){
  if(n.type!==81||N.get(n.values.owner)?.name!=='BODY')continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  if(!bodies.has(n.values.owner))bodies.set(n.values.owner,{});
  bodies.get(n.values.owner)[key]=v[0];
 }
 return bodies;
}

function scope(S,b){
 const F=S.faces.filter(f=>f.body===b),refs=new Map();
 for(const f of F)for(const q of f.loops)for(const c of q.coedges){
  if(!refs.has(c.edge))refs.set(c.edge,[]);
  refs.get(c.edge).push(f);
 }
 const E=[...refs.keys()].map(q=>S.edges.get(q)),V=new Map();
 for(const e of E)for(const x of e.v??[]){
  if(x)V.set(x,S.vertices.get(x).p);
 }
 return {E,V,refs};
}

const h='4803f393c2928c7ea77815e6bda2b3feb954190fb1f4b2448858d1b890ce6101';
const stream=9,ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),name=ix.streams[stream].name;
const targets=new Set([1487]);
let raw;
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const f of fs.readdirSync(path,{recursive:true})){
  if(!f.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(path,f));
  if(createHash('sha256').update(b).digest('hex')===h)raw=b;
 }
}
const streamIndex=P.streams(raw), archive=Buffer.from(streamIndex[name]);
const sections=P.sections(streamIndex[name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
const start=1493085, end=1505283;
assert.equal(archive.toString('ascii',start,start+12),'moLPattern_c');
function field(name){
 const marker=Buffer.concat([Buffer.from([255,254,255,name.length]),Buffer.from(name,'utf16le')]);
 const x=archive.indexOf(marker,start);
 assert(x>=start && x<end);
 const v=x+marker.length+22;
 assert.equal(archive.subarray(v-6,v).toString('hex'),'fffeff000000');
 return v;
}
const parms=Object.fromEntries(['D1','D2','D3','D4'].map(n=>[n,field(n)]));
// The count and pitch fields follow the same six-byte node suffix in this save.
const namesAt=[1493459,1493479];
const refs=namesAt.map((a,i)=>({offset:a,tag:archive.readUInt16LE(a),doc:archive.readUInt16LE(a+2),
  id:archive.readUInt32LE(a+4),seconds:archive.readUInt32LE(a+8),index:archive.readUInt32LE(a+12),
  word:i===1?archive.readInt32LE(a+16):null}));
assert.deepEqual(refs.map(r=>[r.tag,r.doc,r.id,r.index,r.word]),[[0x8042,69,77,11,null],[0x8042,69,1471,1,0]]);
const count=[archive.readUInt32LE(parms.D1),archive.readUInt32LE(parms.D2)];
const pitch=[archive.readDoubleLE(parms.D3),archive.readDoubleLE(parms.D4)];
assert.deepEqual(count,[16,1]);assert.deepEqual(pitch,[.0032,.01]);
const W=new Map(),Q=[];
function scan(S,id,to,segment){
 const a=attributes(S),match=[...a].filter(([,q])=>targets.has(q.LAST_BODY_MODIFYING_FEATURE_ID));
 const W0={S,id,to,segment,a};W.set(segment+':'+id,W0);
 for(const [j,v]of match)Q.push({body:j,owner:v.LAST_BODY_MODIFYING_FEATURE_ID,atom:v.ATOM_ID_2001,state:W0});
}
for(const [i,s]of sections.entries()){
 if(s.kind!=='partition')continue;
 const b=Buffer.from(s.body),base=XT.parse(b,true);
 assert(!base.error);
 scan(base,'final',null,i);
 if(sections[i+1]?.kind!=='deltas')continue;
 const d=delta(Buffer.from(sections[i+1].body),{bytes:b,parsed:base},XT,(g,live)=>{
  if(!g.prev&&g.header[4]===0)W.get(i+':final').to=g.id;
  scan({...base,nodes:[...live.values()]},g.id,g.to,i);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
function geom(M,body,W){
 const N=new Map(W.S.nodes.map(n=>[n.index,n])),tagged=new Map();
 for(const q of N.values()){
  if(q.type!==81||N.get(N.get(q.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const owner=N.get(q.values.owner);if(owner?.type!==14)continue;
  const ix=owner.values.section_node_id??owner.values.node_id;
  const v=q.values.fields.flatMap(x=>N.get(x)?.type===82?Array.from(N.get(x).values.values):[]);
  if(!tagged.has(ix))tagged.set(ix,[]);
  tagged.get(ix).push(v);
 }
 const K=scope(M,body),V=[...K.V],F=M.faces.filter(x=>x.body===body);
 return {V,F:F.map(f=>({id:f.id,displayId:f.displayId,surface:f.surface,claims:tagged.get(f.displayId)??[],
                        loops:f.loops.map(l=>l.coedges.map(c=>{
                         const e=M.edges.get(c.edge);
                         const raw=e.curve.type==='trimmed'?e.curve.basis:e.curve;
                         if(!['line','circle','ellipse'].includes(raw.type))return [c.edge,e.v,raw.type,null];
                         const {c:k,t0,t1}=edgePath(e,M.vertices);
                         const A=[0,.25,.5,.75,1].map(t=>G.curvePoint(k,t0+(t1-t0)*(c.sense?t:1-t)));
                         return [c.edge,e.v,k.type,A];
                        }))})),
         E:K.E.map(e=>[e.id,e.v,e.curve]),owner:W.a.get(body)};
}
function points(f,B){
 const V=new Map(B.V);
 return [...new Set(f.loops.flatMap(l=>l.flatMap(([,v])=>v??[])))].filter(i=>V.has(i)).map(i=>V.get(i));
}
function haus(A,B){
 const dist=(P,Q)=>Math.max(...P.map(p=>Math.min(...Q.map(q=>G.dist(p,q)))));
 return Math.max(dist(A,B),dist(B,A));
}
function loops(f,g,d){
 if(f.loops.length!==g.loops.length)return null;
 const errors=[];
 for(const a of f.loops){
  let more=[];
  for(const b of g.loops){
   if(a.length!==b.length||!a.length)continue;
   for(let shift=0;shift<b.length;shift++){
    const trial=[];
    for(let i=0;i<a.length;i++){
     const [, , ta, A]=a[i], [, , tb, B]=b[(i+shift)%b.length];
     if(ta!==tb||!A||!B)break;
     trial.push(Math.max(...A.map((p,j)=>G.dist(p,G.add(B[j],d)))));
    }
    if(trial.length===a.length)more.push(Math.max(...trial));
   }
  }
  if(!more.length)return null;
  errors.push(Math.min(...more));
 }
 return Math.max(...errors);
}
function supports(f,g,d){
 const a=f.surface,b=g.surface;
 if(a.type!==b.type)return [1,1];
 if(a.type==='plane'){
  const A=G.add(b.p,d);
  return [Math.abs(G.dot(a.n,G.sub(a.p,A))),G.norm(G.cross(a.n,b.n))];
 }
 if(a.type==='cylinder'){
  const A=G.add(b.p,d);
  return [Math.max(G.norm(G.cross(a.a,G.sub(a.p,A))),Math.abs(a.r-b.r)),G.norm(G.cross(a.a,b.a))];
 }
 throw Error(a.type);
}
// The sixth word can change in a copied type-74 name.
const key=(v,lo=0)=>v.slice(lo,lo+5).join(',');
const rows=[];
for(const x of Q){
 const s=x.state,t=W.get(s.segment+':'+s.to),M=build(s.S);
 const own=geom(M,x.body,s);
 let before=[];
 if(t){
  const P=build(t.S);
  before=[...t.a].filter(([b,v])=>v.LAST_BODY_MODIFYING_FEATURE_ID===1471).map(([b])=>geom(P,b,t));
 }
 const hit=before.filter(b=>b.owner.LAST_BODY_MODIFYING_FEATURE_ID===1471);
 assert.equal(hit.length,1);
 const old=hit[0], map=new Map(), all=[];
 function find(r,ignoreWord=false){
  return old.F.filter(f=>f.claims.some(s=>s[1]===r.id&&s[2]===r.seconds&&s[4]===r.index&&
                                      (ignoreWord||r.word===null||s[5]===r.word)));
 }
 const matched=refs.map(r=>find(r));
 assert.deepEqual(matched.map(v=>v.length),[1,1]);
 const [fa,fb]=matched.map(v=>v[0]);
 assert.equal(fa.surface.type,'plane');assert.equal(fb.surface.type,'plane');
 const ids=f=>new Set(f.loops.flatMap(l=>l.map(x=>x[0])));
 const j=ids(fb), common=[...ids(fa)].filter(i=>j.has(i));
 assert.equal(common.length,1);
 const K=old.E.find(([i])=>i===common[0])[2];
 assert.equal(K.type,'line');
 const axis=G.unit(G.cross(fa.surface.n,fb.surface.n));
 assert(G.norm(G.cross(axis,K.d))<1e-12);
 const other=find(refs[1],true).filter(f=>f.id!==fb.id);
 assert.equal(other.length,1);assert.equal(other[0].surface.type,'plane');
 const wrongCap=G.unit(G.cross(fa.surface.n,other[0].surface.n));
 for(const f of old.F)for(const q of f.claims){
  if(!map.has(key(q)))map.set(key(q),new Set());
  map.get(key(q)).add(f);
 }
 for(const f of own.F){
  const names=f.claims.filter(c=>c.length>=14&&c[0]===57&&c[1]===1487&&c[7]===1471);
  if(!names.length)continue;
  const prior=[...new Set(names.flatMap(c=>[...(map.get(key(c,6))??[])]))];
  const ord=[...new Set(names.map(c=>c[4]))];assert.equal(ord.length,1);
  const k=ord[0], a=points(f,own);
  const checked=[];
  for(const g of prior){
   const b=points(g,old), controls=[];
   for(const d0 of [axis,G.mul(axis,-1),wrongCap,G.mul(wrongCap,-1)]){
    const d=G.mul(d0,k*pitch[0]), R=b.map(v=>G.add(v,d));
    controls.push({point:haus(a,R),support:supports(f,g,d),loop:loops(f,g,d)});
   }
   checked.push({before:g.id,vertices:[b.length,a.length],controls});
  }
  all.push({ordinal:k,after:f.id,surface:f.surface.type,loopSizes:f.loops.map(l=>l.length),claims:names.map(c=>({length:c.length,kind:c[6],segment:c[10],word:c[11],matches:(map.get(key(c,6))??new Set()).size})),checked});
 }
 rows.push({owner:x.owner,atom:x.atom,body:x.body,state:s.id,prior:s.to,axisReference:{refs,earlierFaces:[fa.id,fb.id],commonEdge:common[0],axis,edgeDirection:K.d,otherCap:other[0].id,wrongCap},faces:all.sort((a,b)=>a.ordinal-b.ordinal||a.after-b.after)});
}
console.log(JSON.stringify({stream,start,end,parms,count,pitch,rows},null,2));
