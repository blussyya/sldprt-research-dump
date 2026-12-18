'use strict';

// EXP-938. Reflect the named preceding faces across the saved plane.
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
const targets=new Set([919]);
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
const node=973420,word=973547,repeat=0x9b0a;
assert.equal(b.readUInt16LE(node-2),repeat);
assert(b.subarray(word-18,word).equals(Buffer.concat([Buffer.from('000080bf','hex'),Buffer.alloc(14)])));
assert(b.subarray(word+4,word+12).equals(Buffer.from('000000000000ffff','hex')));
const lw=streams[name.replace(/-ResolvedFeatures$/,'-LWDATA')],key=b.readUInt32LE(word);
const mark=Buffer.concat([Buffer.from([255,254,255,12]),Buffer.from('moRefPlane_c','utf16le')]),planes=[];
for(let a=lw.indexOf(mark);a>=0;a=lw.indexOf(mark,a+mark.length)){
 const q=a+mark.length;
 assert(lw[q]===255&&lw[q+1]===254&&lw[q+2]===255&&lw[q+3]<255);
 const p=q+4+2*lw[q+3],xyz=at=>Array.from({length:3},(_,i)=>lw.readDoubleLE(at+8*i));
 planes.push({id:lw.readUInt32LE(p),o:xyz(p+12),n:xyz(p+36)});
}
const selected=planes.filter(q=>q.id===key);
assert.equal(selected.length,1);
const [plane]=selected;
assert.equal(plane.id,5);assert(Math.abs(G.norm(plane.n)-1)<1e-12);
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
assert.equal(rows.length,1);assert.equal(r.state,10760);assert.equal(r.prior,10773);
const old=r.before.find(q=>q.owner.ATOM_ID_2001===130),nr=r.now;
assert.equal(r.atom,131);
const ov=new Map(old.V),nv=new Map(nr.V),of=new Map(old.F.map(f=>[f.id,f]));
const aV=[...nv.values()].filter(v=>[...ov.values()].every(w=>G.dist(v,w)>T)),addedF=nr.F.filter(f=>!of.has(f.id)),out=[];
const reflect=(v,p)=>G.sub(v,G.mul(p.n,2*G.dot(G.sub(v,p.o),p.n)));
const vector=v=>G.sub(v,G.mul(plane.n,2*G.dot(v,plane.n)));
const translate=v=>G.add(v,[.025908,0,0]);
const refs=planes.filter(q=>q.id!==key&&[3,4].includes(q.id));
assert.equal(refs.length,2);
const shifted={n:plane.n,o:G.add(plane.o,G.mul(plane.n,10e-6))};
const points=(f,V)=>[...new Set(f.loops.flatMap(l=>l.flatMap(([,v])=>v??[])).filter(Boolean))]
 .map(v=>V.get(v));
function match(A,B,f){
 const a=A.map(f),b=B;
 const distance=(X,Y)=>Math.max(...X.map(x=>Math.min(...Y.map(y=>G.dist(x,y)))));
 assert(a.length&&b.length);
 return Math.max(distance(a,b),distance(b,a));
}
function sameSupport(A,B){
 if(A.type!==B.type)return false;
 const u=G.sub(reflect(A.p,plane),B.p);
 if(A.type==='cylinder')return Math.abs(A.r-B.r)<=T&&G.norm(G.cross(vector(A.a),B.a))<=T&&G.norm(G.cross(u,B.a))<=T;
 if(A.type==='plane')return G.norm(G.cross(vector(A.n),B.n))<=T&&Math.abs(G.dot(u,B.n))<=T;
 return false;
}
for(const f of addedF){
 const k=f.claims.filter(x=>x[0]===59&&x[1]===919);
 assert.equal(k.length,1);
 const [w]=k,label=w.slice(4,w[4]===54?17:11);
 const src=old.F.filter(c=>c.claims.some(x=>x.slice(0,label.length).join(',')===label.join(',')));
 assert.equal(src.length,1);
 const [s]=src,A=points(s,ov),B=points(f,nv);
 const err=match(A,B,x=>reflect(x,plane)),wrong=refs.map(q=>match(A,B,x=>reflect(x,q)));
 out.push({seed:s.id,face:f.id,ordinal:w[4]===54?w[8]:0,type:f.surface.type,err,wrong,
  support:sameSupport(s.surface,f.surface),shift:match(A,B,x=>reflect(x,shifted)),translation:match(A,B,translate)});
}
const hits=f=>aV.filter(v=>[...ov.values()].some(w=>G.dist(v,f(w))<=T)).length;
const res={file:h,owner:919,atom:r.atom,prior:r.prior,state:r.state,oldAtom:old.owner.ATOM_ID_2001,planeWord:word,
 planeID:key,addedVertices:aV.length,reflectedVertices:hits(x=>reflect(x,plane)),translatedVertices:hits(translate),
 faces:out.sort((a,b)=>a.face-b.face)};
assert(out.length===32&&res.reflectedVertices===68&&res.translatedVertices===68);
assert(out.every(q=>q.err<=T&&q.support&&q.shift>T&&q.wrong.every(v=>v>T)));
assert.equal(out.filter(q=>q.translation>T).length,16);
console.log(JSON.stringify(res,null,2));
