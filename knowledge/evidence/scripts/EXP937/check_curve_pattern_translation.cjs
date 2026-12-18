'use strict';

// EXP-937. Compare the saved pattern inputs with native named seed faces.
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(v=>p.resolve(v));

const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;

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

const h='0739c559259803a1fcaa83be72e5af51e634eb228517e153e2df73b5eb48c61b';
const name='Contents/Config-0-ResolvedFeatures';
const targets=new Set([914]);
let raw;
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const f of fs.readdirSync(path,{recursive:true})){
  if(!f.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(path,f));
  if(createHash('sha256').update(b).digest('hex')===h)raw=b;
 }
}
const streams=P.streams(raw);
const b=streams[name],sections=P.sections(streams[name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
const classAt=b.indexOf(Buffer.from('moCurvePattern_c'));
assert.equal(classAt,896238);
const mark=n=>Buffer.concat([Buffer.from([255,254,255,n.length]),Buffer.from(n,'utf16le')]);
const offsets=new Map();
for(const text of ['D1','D3','D2','D4']){
 const m=mark(text),a=b.indexOf(m,classAt),v=a+m.length+18;
 assert(a>=classAt&&a<973420&&b[v-8]===255&&b[v-7]===255);
 offsets.set(text,v);
}
const count=b.readUInt32LE(offsets.get('D1')),step=b.readDoubleLE(offsets.get('D3'));
const dir=Array.from({length:3},(_,i)=>b.readDoubleLE(969796+8*i));
assert.equal(count,8);assert.equal(step,.00635);assert.equal(b.readUInt32LE(offsets.get('D2')),1);
assert.equal(b.readDoubleLE(offsets.get('D4')),.05);assert(Math.abs(G.norm(dir)-1)<1e-12);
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
                        loops:f.loops.map(l=>l.coedges.map(c=>[c.edge,M.edges.get(c.edge)?.v]))})),
         E:K.E.map(e=>[e.id,e.v,e.curve]),owner:W.a.get(body)};
}
const rows=[];
for(const x of Q){
 const s=x.state,t=W.get(s.segment+':'+s.to),M=build(s.S);
 const own=geom(M,x.body,s);
 let before=[];
 if(t){
  const P=build(t.S);
  before=[...t.a].filter(([b,v])=>v.ATOM_ID_2001).map(([b])=>geom(P,b,t));
 }
 rows.push({owner:x.owner,atom:x.atom,body:x.body,state:s.id,prior:s.to,now:own,before});
}
const [r]=rows;
assert.equal(rows.length,1);assert.equal(r.state,10773);assert.equal(r.prior,10780);
const old=r.before.find(q=>q.owner.ATOM_ID_2001===129),nr=r.now;
assert.equal(r.atom,130);
const ov=new Map(old.V),nv=new Map(nr.V),of=new Map(old.F.map(f=>[f.id,f]));
const addedV=[...nv.values()].filter(v=>[...ov.values()].every(w=>G.dist(v,w)>T));
const addedF=nr.F.filter(f=>!of.has(f.id)),out=[];
const points=(f,V)=>[...new Set(f.loops.flatMap(l=>l.flatMap(([,v])=>v??[])).filter(Boolean))]
 .map(v=>V.get(v));
function match(A,B,d){
 const a=A.map(x=>G.add(x,d)),b=B;
 const distance=(X,Y)=>Math.max(...X.map(x=>Math.min(...Y.map(y=>G.dist(x,y)))));
 assert(a.length&&b.length);
 return Math.max(distance(a,b),distance(b,a));
}
function sameSupport(A,B,d){
 if(A.type!==B.type)return false;
 const u=G.sub(G.add(A.p,d),B.p);
 if(A.type==='cylinder')return Math.abs(A.r-B.r)<=T&&G.norm(G.cross(A.a,B.a))<=T&&G.norm(G.cross(u,B.a))<=T;
 if(A.type==='plane')return G.norm(G.cross(A.n,B.n))<=T&&Math.abs(G.dot(u,B.n))<=T;
 return false;
}
for(let n=1;n<count;n++){
 const d=G.mul(dir,step*n),v=addedV.filter(x=>[...ov.values()].some(y=>G.dist(x,G.add(y,d))<=T)).length;
 const raw=addedF.filter(f=>f.claims.some(k=>k[0]===54&&k[1]===914&&k[4]===n));
 assert.equal(raw.length,4);
 const F=[];
 for(const f of raw){
  const [w]=f.claims.filter(k=>k[0]===54&&k[1]===914&&k[4]===n);
  const owns=k=>old.F.filter(c=>c.claims.some(x=>x.slice(0,7).join(',')===k.slice(6,13).join(',')));
  const seeds=owns(w);assert.equal(seeds.length,1);
  const [s]=seeds,A=points(s,ov),B=points(f,nv);
  const err=match(A,B,d),opposite=match(A,B,G.mul(d,-1)),late=match(A,B,G.mul(dir,step*(n+1)));
  const altered=owns(w.map((v,i)=>i===10?v+1:v)).map(g=>match(points(g,ov),B,d));
  F.push({seed:s.id,face:f.id,type:f.surface.type,err,opposite,late,altered,
          support:sameSupport(s.surface,f.surface,d)});
 }
 out.push({ordinal:n,vertices:v,faces:F.sort((a,b)=>a.face-b.face)});
}
assert(addedV.length===60&&addedF.length===32);
assert(out.filter(q=>q.vertices===8&&q.faces.every(f=>f.err<=T&&f.support)).length===4);
assert(out.slice(4).every(q=>!q.vertices&&q.faces.every(f=>f.err>T)));
assert(out.every(q=>q.faces.every(f=>f.late>T&&f.opposite>T&&f.altered.every(e=>e>T))));
console.log(JSON.stringify({file:h,owner:914,atom:r.atom,state:r.state,prior:r.prior,
  oldAtom:old.owner.ATOM_ID_2001,count,step,secondCount:1,D4:.05,
  fieldOffsets:Object.fromEntries(offsets),directionOffset:969796,
  addedVertices:addedV.length,addedFaces:addedF.length,out},null,2));
