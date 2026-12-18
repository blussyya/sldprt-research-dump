'use strict';

// EXP-930. Check the older corner and new trim endpoints in each owning configuration.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,reader,rows]=process.argv.slice(2).map(v=>p.resolve(v));
const all=JSON.parse(fs.readFileSync(rows));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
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

function predict(q,B,A){
 const r=q.radius,C=q.centre;
 if(r===0)return {name:q.name,zero:true};
 const O=[...B.V].filter(([,v])=>Math.abs(G.dist(v,C)-r*Math.SQRT2)<=T);
 const hits=[];
 for(const [id,v] of O){
  const rays=[];
  for(const e of B.E){
   if(e.curve.type!=='line'||!e.v?.every(Boolean)||!e.v.includes(id))continue;
   const Q=B.V.get(e.v.find(x=>x!==id)),length=G.dist(v,Q);
   if(length<=r+T)continue;
   const X=G.add(v,G.mul(G.sub(Q,v),r/length));
   if(Math.abs(G.dist(X,C)-r)<=T)rays.push({edge:e.id,p:X});
  }
  for(const R of rays){
   const coords=[R.p,G.sub(G.add(v,C),R.p)],pair=coords.map(q=>[...A.V].filter(([,p])=>G.dist(q,p)<=T));
   if(pair.some(z=>z.length!==1))continue;
   const vertices=pair.map(a=>a[0][0]),E=A.E.filter(z=>z.v?.includes(vertices[0])&&z.v?.includes(vertices[1]));
   if(E.length!==1)continue;
   const err=Math.max(...coords.map((p,j)=>G.dist(p,pair[j][0][1])));
   hits.push({old:id,beforeRay:R.edge,endpoints:vertices,trim:E[0].id,curve:E[0].curve.type,metres:err});
  }
 }
 const distinct=[...new Map(hits.map(x=>[x.old+':'+x.trim,x])).values()];
 return {name:q.name,oldCandidates:O.length,predictions:distinct};
}

function measure(raw,R,name){
 const pack=raw[name.replace(/-ResolvedFeatures$/,'-Partition')];
 if(!pack)return {withoutPartition:true,states:[]};
 const out=P.sections(pack,0).out,W=new Map(),targets=[];
 function visit(V,id,to,section){
  const a=attributes(V),own=[...a].filter(([,q])=>q.LAST_BODY_MODIFYING_FEATURE_ID===R.feature&&
    (R.firstLiteralAtom===null||q.ATOM_ID_2001===R.firstLiteralAtom));
  const x={V,id,to,section,a};
  W.set(section+':'+id,x);
  for(const [b,v]of own)targets.push({frame:x,body:b,atom:v.ATOM_ID_2001});
 }
 for(const [i,s]of out.entries()){
  if(s.kind!=='partition')continue;
  const b=Buffer.from(s.body),base=XT.parse(b,true);
  if(base.error)return {decodeError:true,states:[]};
  visit(base,'final',null,i);
  if(out[i+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(out[i+1].body),{bytes:b,parsed:base},XT,(g,V)=>{
   if(g.prev===0&&g.header[4]===0)W.get(i+':final').to=g.id;
   visit({...base,nodes:[...V.values()]},g.id,g.to,i);
  });
  if(d.error||Object.keys(d.mismatch??{}).length)return {replayError:true,states:[]};
 }
 const M=new Map(),states=[];
 function memo(F){
  if(!M.has(F)){
   const errors=topology(F.V).errors;
   if(errors.length)throw Error('native topology check failed');
   M.set(F,build(F.V));
  }
  return M.get(F);
 }
 for(const {frame:S,body,atom}of targets){
  const prior=W.get(S.section+':'+S.to),before=[...prior?.a??[]].filter(([,q])=>q.ATOM_ID_2001===atom&&
                         q.LAST_BODY_MODIFYING_FEATURE_ID!==R.feature);
  if(before.length!==1){
   states.push({state:S.id,prior:S.to,atom,withoutOwnerBefore:true});
   continue;
  }
  try{
   const B=scope(memo(prior),before[0][0]),A=scope(memo(S),body);
   states.push({state:S.id,prior:S.to,atom,rows:R.sections.map(q=>predict(q,B,A))});
  }catch(e){states.push({state:S.id,prior:S.to,atom,geometryError:true});}
 }
 return {states};
}

const want=new Map();
for(const q of all.records){
 if(!want.has(q.file))want.set(q.file,[]);
 want.get(q.file).push(q);
}
const found=[];
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const rel of fs.readdirSync(path,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(path,rel)),h=createHash('sha256').update(bytes).digest('hex');
  const Q=want.get(h);
  if(!Q)continue;
  want.delete(h);
  const streams=P.streams(bytes),index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const R of Q)found.push({file:h,save:R.save,stream:R.stream,feature:R.feature,positive:R.sections.filter(q=>q.radius>0).length,
                       distinctPositive:new Set(R.sections.filter(q=>q.radius>0).map(q=>q.radius)).size,
                       counted:[R.edgeListWithCount[1],R.vertexListWithCount[1]],...measure(streams,R,index.streams[R.stream].name)});
 }
}
assert.equal(want.size,0);
console.log(JSON.stringify(found.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.feature-b.feature),null,2));
