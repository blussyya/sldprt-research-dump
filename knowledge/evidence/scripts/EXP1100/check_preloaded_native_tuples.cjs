'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},wanted=new Map(),out=[];
const controls=[-4,-2,2,4];
for(const q of JSON.parse(fs.readFileSync(report))){
 const type=q.family==='moFromSktEnt3IntSurfIdRep_c'?83:q.family==='moEndFace3IntSurfIdRep_c'?81:null;
 if(type===null)throw Error('unregistered input class');
 if(!wanted.has(q.file))wanted.set(q.file,[]);
 wanted.get(q.file).push({...q,type,ownerStates:0,states:0,hits:[],moved:[[],[],[],[]]});
}
function nativeFaceNames(nodes){
 const N=new Map(nodes.map(x=>[x.index,x])),by=new Map();
 for(const r of N.values()){
  if(r.type!==81||N.get(N.get(r.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(r.values.owner);
  if(f?.type!==14)continue;
  const v=r.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length<5||(v[0]!==81&&v[0]!==83))continue;
  const key=[v[0],v[1],v[2]>>>0].join(':');
  if(!by.has(key))by.set(key,[]);
  const body=N.get(f.values.shell||f.values.front_shell)?.values.body??0;
  by.get(key).push({v:v.slice(4,7),id:(f.values.node_id??f.index)+':'+body,ptr:f.index});
 }
 return by;
}
const same=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
function match(nodes,Q,stage){
 const by=nativeFaceNames(nodes);
 for(const r of Q){
  r.states++;
  const hits=by.get([r.type,r.owner,r.stamp].join(':'));
  if(!hits)continue;
  r.ownerStates++;
  const correct=hits.filter(n=>same(n.v,r.keys));
  if(correct.length)r.hits.push([stage,correct]);
  for(const [j,z]of r.shifted.entries()){
   const other=hits.filter(n=>same(n.v,z));
   if(other.length)r.moved[j].push([stage,other]);
  }
 }
}
function result(q){
 const hits=q.hits;
 const ids=[...new Set(hits.flatMap(([,arr])=>arr.map(x=>x.id)))].sort();
 const moved=q.moved.map(h=>({states:h.length,sharesId:h.some(([,arr])=>arr.some(x=>ids.includes(x.id)))}));
 return {file:q.file,stream:q.stream,code:q.code,at:q.at,end:q.end,family:q.family,nativeType:q.type,
         states:q.states,ownerStates:q.ownerStates,matchedStates:hits.length,
         ambiguousStates:hits.filter(([,a])=>new Set(a.map(x=>x.ptr)).size>1).length,ids,moved};
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),id=createHash('sha256').update(raw).digest('hex');
 if(!wanted.has(id))continue;
 const W=wanted.get(id);wanted.delete(id);
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,id+'.json.gz')))),S=P.streams(raw,codec);
 for(const i of new Set(W.map(x=>x.stream))){
  const Q=W.filter(x=>x.stream===i), name=ix.streams.find(x=>x.id===i).name;
  const b=S[name],n=S[name.replace(/-ResolvedFeatures$/,'-Partition')];
  for(const r of Q){
   const tuple=j=>[0,4,8].map(k=>b.readInt32LE(r.at+16+j+k));
   if(!same(tuple(0),r.keys))throw Error('source keys changed');
   r.shifted=controls.map(tuple);
  }
  const sections=P.sections(n,0,codec).out;
  for(const [j,t]of sections.entries()){
   if(t.kind!=='partition')continue;
   const bytes=Buffer.from(t.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   match(parsed.nodes,Q,[j,null]);
   if(sections[j+1]?.kind==='deltas')delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>match([...live.values()],Q,[j,g.id]));
  }
  out.push(...Q.map(result));
 }
}
if(wanted.size)throw Error('missing original fixture');
out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at);
console.log(JSON.stringify({controls,rows:out},null,1));
