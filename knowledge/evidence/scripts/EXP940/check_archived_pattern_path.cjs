'use strict';

// EXP-940. Compare the archived line-and-arc path with the named native supports.
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const path=JSON.parse(fs.readFileSync(0,'utf8'));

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
const [r0]=rows;
assert.equal(rows.length,1);assert.equal(r0.state,10773);assert.equal(r0.prior,10780);
const old=r0.before.find(q=>q.owner.ATOM_ID_2001===129),nr=r0.now;
assert.equal(r0.atom,130);
const ov=new Map(old.V),nv=new Map(nr.V),of=new Map(old.F.map(f=>[f.id,f]));
const addedF=nr.F.filter(f=>!of.has(f.id)),out=[];
assert.equal(path.file,h);assert.equal(path.sketch,909);assert.equal(path.planeID,876);
assert.equal(addedF.length,32);assert(G.dist(path.direction,dir)<1e-12);
const {length:L,radius:R,normal,centre,join,start}=path;
assert.equal(step,path.step);
function rotate(q,t){
 return G.add(G.add(G.mul(q,Math.cos(t)),G.mul(G.cross(normal,q),Math.sin(t))),
    G.mul(normal,G.dot(normal,q)*(1-Math.cos(t))));
}
const points=(f,V)=>[...new Set(f.loops.flatMap(l=>l.flatMap(([,v])=>v??[])).filter(Boolean))]
 .map(v=>V.get(v));
function error(A,B){
 const distance=(X,Y)=>Math.max(...X.map(x=>Math.min(...Y.map(y=>G.dist(x,y)))));
 assert(A.length&&B.length);
 return Math.max(distance(A,B),distance(B,A));
}
const seedR=old.F.filter(f=>f.surface.type==='cylinder'&&f.claims.some(q=>q[0]===83&&q[1]===874&&[16,18].includes(q[4])))
 .map(q=>q.surface.r);
assert.equal(seedR.length,2);assert(Math.abs(seedR[0]-seedR[1])<1e-12);
const r=seedR[0];
function at(n,curveRadius=R,sign=1){
 const delta=n*step;
 if(delta<=L)return {base:G.add(start,G.mul(dir,delta)),angle:0};
 const angle=sign*(delta-L)/curveRadius;
 return {base:G.add(centre,rotate(G.sub(join,centre),angle)),angle};
}
function apply(p,q,mode=1){
 const d=rotate(dir,q.angle),z=G.add(q.base,rotate(G.sub(p,start),q.angle));
 if(mode===2)return G.add(z,G.mul(G.sub(d,dir),r));
 return G.add(z,G.mul(d,mode*r*(1-Math.cos(q.angle))));
}
function check(A,B,q,mode){
 const u=A.a??A.n,v=B.a??B.n;
 const direction=G.norm(G.cross(rotate(u,q.angle),v));
 const flip=G.dot(rotate(u,q.angle),v)<0;
 const offset=G.sub(apply(A.p,q,mode),B.p);
 const dist=A.type==='cylinder'?G.norm(G.cross(offset,v)):Math.abs(G.dot(offset,v));
 const radiusError=Math.abs((A.r??0)-(B.r??0));
 return {direction,flip,dist,radiusError};
}
for(let n=1;n<count;n++){
 const q=at(n),seq=[];
 for(const f of addedF){
  const [w]=f.claims.filter(k=>k[0]===54&&k[1]===914&&k[4]===n);
  if(!w)continue;
  const [s,...rest]=old.F.filter(c=>c.claims.some(x=>x.slice(0,7).join(',')===w.slice(6,13).join(',')));
  assert(s&&!rest.length);
  const A=s.surface,B=f.surface,ap=points(s,ov),bp=points(f,nv);
  assert.equal(A.type,B.type);
  seq.push({seed:s.id,face:f.id,type:A.type,role:w[10],
     fit:check(A,B,q,1),uncorrected:check(A,B,q,0),reversed:check(A,B,at(n,R,-1),1),
     wrongRadius:check(A,B,at(n,R+.0005),1),opposite:check(A,B,q,-1),
     otherShift:check(A,B,q,2),vertices:error(ap.map(v=>apply(v,q)),bp),
     otherShiftVertices:error(ap.map(v=>apply(v,q,2)),bp)});
 }
 assert.equal(seq.length,4);
 out.push({ordinal:n,angle:q.angle,tangentCorrection:r*(1-Math.cos(q.angle)),
           faces:seq.sort((a,b)=>a.face-b.face)});
}
const ok=q=>q.direction<=1e-10&&q.dist<=T&&q.radiusError<=T;
assert(out.every(q=>q.faces.every(f=>ok(f.fit)&&ok(f.otherShift))));
assert(out.slice(4).every(q=>q.faces.every(f=>!ok(f.uncorrected)&&!ok(f.reversed)&&
  !ok(f.wrongRadius)&&!ok(f.opposite)&&f.vertices>T&&f.otherShiftVertices>T)));
console.log(JSON.stringify({file:h,owner:914,atom:r0.atom,state:r0.state,prior:r0.prior,sketch:path.sketch,
  profileWord:path.referenceWord,planeWord:path.planeWord,planeID:path.planeID,
  lineLabels:path.lineLabels,arcLabels:path.arcLabels,lineSlots:path.lineSlots,arcSlots:path.arcSlots,
  step,pathLineLength:L,pathArcRadius:R,fullArcAngle:path.arcAngle,seedRadius:r,out},null,2));
