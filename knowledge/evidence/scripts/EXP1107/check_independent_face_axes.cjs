'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const W=new Map(),R=[],A=1e-10,T=1e-9,excluded=[];
for(const row of JSON.parse(fs.readFileSync(report)).rows){
 if(!W.has(row.file))W.set(row.file,[]);
 const lookup=new Map();
 for(const e of row.entries){
  if(!lookup.has(e[0]))lookup.set(e[0],[]);
  lookup.get(e[0]).push(e);
 }
 W.get(row.file).push({...row,lookup,tests:new Map(),stages:new Map()});
}
function residual(s,N,kind,[a,b,C]){
 const U=G.unit(N);
 if(kind==='line'&&s.name==='PLANE'&&Math.abs(G.dot(U,s.values.normal))<=A){
  const n=G.unit(s.values.normal);
  return Math.max(...[a,b].map(v=>Math.abs(G.dot(n,G.sub(v,s.values.pvec)))));
 }
 if(kind==='arc'&&s.name==='CYLINDER'&&C){
  const V=G.unit(s.values.axis);
  if(G.norm(G.cross(U,V))>A)return null;
  const d=G.sub(C,s.values.pvec),perp=G.sub(d,G.mul(V,G.dot(d,V)));
  return Math.max(G.norm(perp),...([a,b].map(v=>Math.abs(G.dist(v,C)-s.values.radius))));
 }
 return null;
}
function test(nodes,queries,stage){
 const n=new Map(nodes.map(v=>[v.index,v])),props=[],last=new Map();
 for(const r of nodes){
  if(r.type!==81)continue;
  const name=n.get(n.get(r.values.definition)?.values.identifier)?.values.string;
  if(!['FACE_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
  const v=r.values.fields.flatMap(j=>n.get(j)?.type===82?Array.from(n.get(j).values.values):[]);
  if(name==='LAST_BODY_MODIFYING_FEATURE_ID'&&v.length===1)last.set(r.values.owner,v[0]);
  if(name==='FACE_ID_2001'&&v.length>=7&&v[0]===83&&v[5]===-1&&v[6]===0){
   const f=n.get(r.values.owner),s=n.get(f?.values.surface),b=n.get(f?.values.shell||f?.values.front_shell)?.values.body;
   if(f?.type===14&&s&&b)props.push({f,s,b,owner:v[1],source:v[4]});
  }
 }
 for(const q of queries)for(const x of props){
  if(x.owner!==q.owner||last.get(x.b)!==q.owner)continue;
  const e=q.lookup.get(x.source);
  if(e?.length!==1)continue;
  const [,kind,at,plus,minus]=e[0];
  const a=residual(x.s,q.normal,kind,plus),b=residual(x.s,q.normal,kind,minus);
  if(a===null||b===null)continue;
  const face=x.f.values.node_id??x.f.index;
  const k=[face,x.b,at,x.s.name].join(':');
  const key=[...stage,x.b].join(':');
  if(!q.stages.has(key))q.stages.set(key,{unchanged:new Set(),flip:new Set()});
  if(a<=T&&b>T)q.stages.get(key).unchanged.add(face);
  if(a>T&&b<=T)q.stages.get(key).flip.add(face);
  if(!q.tests.has(k))q.tests.set(k,{source:x.source,at,kind,surface:x.s.name,plus:a,minus:b});
  const v=q.tests.get(k);
  v.plus=Math.min(v.plus,a);v.minus=Math.min(v.minus,b);
 }
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex');
 if(!W.has(h))continue;
 const Q=W.get(h);W.delete(h);
 try{
  const all=P.streams(raw,codec),ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const i of new Set(Q.map(x=>x.stream))){
   const name=ix.streams.find(x=>x.id===i).name,src=all[name.replace(/-ResolvedFeatures$/,'-Partition')];
   if(!src){excluded.push([h,i,'missing native stream']);continue;}
   const sections=P.sections(src,0,codec).out,only=Q.filter(x=>x.stream===i);
   for(const [j,s]of sections.entries()){
    if(s.kind!=='partition')continue;
    const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
    if(parsed.error)continue;
    test(parsed.nodes,only,[j,null]);
    if(sections[j+1]?.kind==='deltas')delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>test([...live.values()],only,[j,g.id]));
   }
  }
 }catch(e){excluded.push([h,null,e.name]);}
 for(const q of Q){
  const counts={both:0,unchanged:0,flip:0,neither:0},checks=[];
  for(const [key,t]of [...q.tests].sort((a,b)=>a[0].localeCompare(b[0]))){
   counts[t.plus<=T?(t.minus<=T?'both':'unchanged'):(t.minus<=T?'flip':'neither')]++;
   checks.push({native:key,...t});
  }
  R.push({file:q.file,stream:q.stream,code:q.code,owner:q.owner,child:q.child,pose:q.pose,oblique:q.oblique,counts,checks,mixedStates:[...q.stages].filter(([,v])=>v.unchanged.size&&v.flip.size).map(([k,v])=>[k,[...v.unchanged].sort((a,b)=>a-b),[...v.flip].sort((a,b)=>a-b)])});
 }
}
console.log(JSON.stringify({excluded,missing:[...W.keys()],rows:R.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.pose-b.pose)},null,1));
