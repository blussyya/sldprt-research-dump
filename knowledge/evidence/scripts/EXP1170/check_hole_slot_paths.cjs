'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const out=[],W=new Map();
for(const data of JSON.parse(fs.readFileSync(report)).result){
 const t=data.pairs.filter(([,x])=>x.same&&!x.isCoaxial);
 if(!t.length)continue;
 if(!W.has(data.file))W.set(data.file,[]);
 W.get(data.file).push({...data,pairs:t});
}
function proof(m,targets,stage){
 if(!targets.length)return;
 let model;
 try{model=build(m);}catch{ return; }
 const F=new Map(model.faces.map(f=>[f.id,f])),edges=new Map();
 const eachEdge=f=>[...new Set(f.loops.flatMap(l=>l.coedges.map(e=>e.edge)))];
 for(const a of model.faces)for(const id of eachEdge(a)){
  if(!edges.has(id))edges.set(id,new Set());
  edges.get(id).add(a.id);
 }
 const near=a=>new Set(eachEdge(a).flatMap(id=>[...(edges.get(id)??[])].filter(i=>i!==a.id)));
 const N=new Map(m.nodes.map(a=>[a.index,a])),nameLists=new Map();
 for(const at of m.nodes){
  if(at.type!==81||N.get(N.get(at.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(at.values.owner),w=N.get(at.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w.length!==6||w[0]!==49)continue;
  const b=N.get(f.values.shell||f.values.front_shell)?.values.body;
  const id=f.values.node_id??f.index,a=F.get(id);
  if(b==null||a?.surface.type!=='cylinder')continue;
  const k=[b,w[1],w[2]>>>0,w[5]].join(':');
  if(!nameLists.has(k))nameLists.set(k,{body:b,owner:w[1],leaf:w[5],faces:new Map()});
  nameLists.get(k).faces.set(id,a);
 }
 function link(A,B){
  const s=A.surface,t=B.surface;
  const offset=G.norm(G.cross(G.sub(s.p,t.p),s.a)),axis=G.norm(G.cross(s.a,t.a));
  if(axis>1e-10)return null;
  if(offset<=1e-9)return {kind:'coaxial',residualMetres:offset,from:A.id,to:B.id};
  if(Math.abs(s.r-t.r)>1e-9)return null;
  const aNear=near(A),bNear=near(B),planes=[];
  for(const id of aNear){
   if(!bNear.has(id))continue;
   const u=F.get(id).surface;
   if(u.type!=='plane'||Math.abs(G.dot(u.n,s.a))>1e-10||Math.abs(G.dot(u.n,t.a))>1e-10)continue;
   const e1=Math.abs(Math.abs(G.dot(u.n,G.sub(s.p,u.p)))-s.r);
   const e2=Math.abs(Math.abs(G.dot(u.n,G.sub(t.p,u.p)))-t.r);
   if(Math.max(e1,e2)<=1e-9)planes.push({face:id,residual:Math.max(e1,e2),n:u.n,side:G.dot(u.n,G.sub(s.p,u.p))});
  }
  const duo=[];
  for(let i=0;i<planes.length;i++)for(let j=i+1;j<planes.length;j++){
   const a=planes[i],b=planes[j],sign=G.dot(a.n,b.n)>0?1:-1;
   if(G.norm(G.cross(a.n,b.n))<=1e-10&&a.side*b.side*sign<0)duo.push([a,b]);
  }
  if(duo.length!==1)return null;
  return {kind:'parallelTangentWalls',walls:duo[0].map(u=>u.face),axisGapMetres:offset,
          residualMetres:Math.max(...duo[0].map(u=>u.residual)),from:A.id,to:B.id};
 }
 function path(group,start,goal){
  const seen=new Set([start]),stack=[[start,[]]];
  while(stack.length){
   const [at,steps]=stack.shift();
   if(at===goal)return steps;
   for(const [other,B]of group){
    if(seen.has(other))continue;
    const w=link(group.get(at),B);
    if(!w)continue;
    seen.add(other);stack.push([other,[...steps,w]]);
   }
  }
  return null;
 }
 for(const q of targets){
  const [j,body,owner,aId,bId]=q[0],expect=q[1];
  for(const group of nameLists.values()){
   if(group.body!==body||group.owner!==owner||group.leaf!==expect.leafPair[0])continue;
   if(!group.faces.has(aId)||!group.faces.has(bId))continue;
   const s=group.faces.get(aId).surface,t=group.faces.get(bId).surface;
   const gap=G.norm(G.cross(G.sub(s.p,t.p),s.a));
   if(Math.abs(gap-expect.maxOffsetMetres)>1e-9)continue;
   q[2].push({stage,gapMetres:gap,path:path(group.faces,aId,bId)});
  }
 }

}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(bytes).digest('hex'),Q=W.get(h.slice(0,8));
 if(!Q)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(bytes,codec);
 for(const q of Q){
  const P0=Ss[M.streams.find(s=>s.id===q.i).name.replace(/-ResolvedFeatures$/,'-Partition')];
  const sections=P.sections(P0,0,codec).out;
  const jobs=q.pairs.map(q=>[...q,[]]);
  for(const [j,v]of sections.entries()){
   if(v.kind!=='partition')continue;
   const rr=jobs.filter(q=>q[0][0]===j);
   if(!rr.length)continue;
   const raw=Buffer.from(v.body),parsed=XT.parse(raw,true);
   if(parsed.error)continue;
   proof(parsed,rr,[j,null]);
   if(sections[j+1]?.kind!=='deltas')continue;
   const wants=rr.map(q=>[q[0],q[1],[]]);
   const r=delta(Buffer.from(sections[j+1].body),{bytes:raw,parsed},XT,(g,live)=>proof({...parsed,nodes:[...live.values()]},wants,[j,g.id]));
   if(r.error||Object.keys(r.mismatch??{}).length)continue;
   for(const [i,q]of wants.entries())rr[i][2].push(...q[2]);
  }
  out.push({file:q.file,stream:q.i,code:q.code,comparisons:jobs.map(([ids,prior,m])=>({
   ids,leaf:prior.leafPair[0],checked:m.length,paths:m.filter(a=>a.path).length,best:m.filter(a=>a.path).sort((a,b)=>a.path.length-b.path.length)[0]??null
  }))});
 }
}
if(W.size)throw Error('missing fixture');
console.log(JSON.stringify(out,null,1));
