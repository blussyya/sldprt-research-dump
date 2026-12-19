'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,scripts,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},W=new Map(),O=[];
for(const r of JSON.parse(fs.readFileSync(report))){
 if(!W.has(r.file))W.set(r.file,[]);
 W.get(r.file).push(r);
}
const first=(r,id)=>{if(!r.has(id))r.set(id,[]);return r.get(id);};
function bodyAtoms(parsed){
 const N=new Map(parsed.nodes.map(x=>[x.index,x])),A=new Map(),H=new Set(parsed.hidden??[]);
 for(const n of parsed.nodes){
  if(n.type!==81)continue;
  const body=N.get(n.values.owner),label=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(body?.type!==12||label!=='ATOM_ID_2001')continue;
  const cells=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(cells.length!==1)continue;
  first(A,cells[0]).push({ptr:body.index,type:body.values.body_type,hidden:H.has(body.index)});
 }
 return A;
}
function extractGroup(all,name){
 const native={root:null,states:0,parserErrors:0,seen:new Map(),forkStates:0,mainStates:0};
 try{
  const current=P.assemble(all,name,codec,{});
  if(!current.parsed.error)native.root=bodyAtoms(current.parsed);
 }catch(e){native.parserErrors++;}
 function record(parsed,j,id,branch){
  native.states++;
  if(branch==='fork')native.forkStates++;
  if(branch==='main')native.mainStates++;
  for(const [atom,pts]of bodyAtoms(parsed))
   for(const q of pts)first(native.seen,atom).push([j,id,q.ptr,q.type,branch]);
 }
 const streams=P.sections(all[name],0,codec).out;
 for(const [j,t]of streams.entries()){
  if(t.kind!=='partition')continue;
  const bytes=Buffer.from(t.body);let parsed;
  try{parsed=XT.parse(bytes,true);}catch(e){native.parserErrors++;continue;}
  if(parsed.error){native.parserErrors++;continue;}
  record(parsed,j,null,'base');
  const d=streams[j+1];
  if(d?.kind!=='deltas')continue;
  try{delta(Buffer.from(d.body),{bytes,parsed},XT,(q,live)=>{
   record({...parsed,nodes:[...live.values()]},j,q.id,q.header[4]===1?'fork':'main');
  });}catch(e){native.parserErrors++;}
 }
 return native;
}
function result(q,n){
 const extra=new Set(q.extraKeys),all=new Set([...q.allKeys,...q.secondKeys]);
 return {...q,readHead:!!n.root,replayed:n.states,mainStates:n.mainStates,forkStates:n.forkStates,parserErrors:n.parserErrors,
  hits:[...all].sort((a,b)=>a-b).map(key=>{
   const root=n.root?.get(key)??[],prior=n.seen.get(key)??[],pointers=[...new Set(prior.map(x=>x[2]))].sort((a,b)=>a-b);
   return {key,compactOnly:extra.has(key),secondWord:q.secondKeys.includes(key),root,historyPointers:pointers,
           historyStates:new Set(prior.map(x=>x.slice(0,2).join(':'))).size,
           firstHistory:prior[0]??null};
  })};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(raw).digest('hex');
 if(!W.has(h))continue;
 const Q=W.get(h);W.delete(h);
 const all=P.streams(raw,codec),S=Object.fromEntries(Object.entries(all).filter(([k])=>!/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 for(const i of new Set(Q.map(q=>q.config))){
  const wanted=Q.filter(q=>q.config===i);
  const matches=i===null?[]:Object.keys(S).filter(k=>new RegExp('(?:^|/)Config-'+i+'-Partition$','i').test(k));
  if(matches.length!==1){
   for(const q of wanted)O.push({...q,readHead:false,replayed:0,error:!matches.length?'configuration partition unavailable':'multiple partitions'});
   continue;
  }
  const n=extractGroup(S,matches[0]);
  for(const q of wanted)O.push(result(q,n));
 }
}
if(W.size)throw Error('missing source files');
console.log(JSON.stringify(O.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at),null,1));
