'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC]=process.argv.slice(2).map(x=>p.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const W=new Map(),rows=[];
for(const q of JSON.parse(fs.readFileSync(SC)).rows){
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push(q);
}
const sha=b=>createHash('sha256').update(b).digest('hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
const compare=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
function inspect(nodes){
 const N=new Map(nodes.map(n=>[n.index,n]));
 function record(f,w){
  const S=(N.get(f.values.shell)??N.get(f.values.front_shell))?.values?.body;
  const links=new Map(),loops=new Set();
  let valid=Boolean(S);
  for(let x=f.values.loop;x;){
   const loop=N.get(x);
   if(loop?.name!=='LOOP'||loops.has(x)||loop.values.face!==f.index){valid=false;break;}
   loops.add(x);
   const root=loop.values.fin,fins=new Set();
   for(let t=root;t;){
    const fin=N.get(t);
    if(!fin||fins.has(t)||fin.values.loop!==x){valid=false;break;}
    fins.add(t);
    if(fin.values.edge){
     const edge=N.get(fin.values.edge);
     if(edge?.name!=='EDGE'){valid=false;break;}
     if(!links.has(fin.values.edge))links.set(fin.values.edge,[]);
     links.get(fin.values.edge).push(t);
    }
    t=fin.values.forward;
    if(t===root)break;
    if(!t){valid=false;break;}
   }
   if(!valid)break;
   x=loop.values.next;
  }
  return {face:f.values.node_id??null,idx:f.index,body:S??null,w,valid,links};
 }
 const F=[];
 for(const t of nodes){
  if(t.type!==81)continue;
  if(txt(N.get(N.get(t.values.definition)?.values.identifier)?.values.string)!=='FACE_ID_2001')continue;
  const f=N.get(t.values.owner);
  if(f?.name!=='FACE')continue;
  const w=Array.from(N.get(t.values.fields?.[2])?.values?.values??[]);
  if(w.length<5||w[3]!==0)continue;
  F.push(record(f,w));
 }
 return [F,N];
}
function joined(u,v,N){
 const rows=[];
 for(const a of u)for(const b of v){
  if(!a.valid||!b.valid||a.idx===b.idx||a.body!==b.body)continue;
  const ed=[];
  for(const [i,L] of a.links){
   if(!b.links.has(i))continue;
   const edge=N.get(i), pairs=[];
   for(const j of L)for(const k of b.links.get(i)){
    const u=N.get(j),v=N.get(k);
    if(j===k||u?.values.edge!==i||v?.values.edge!==i||u.values.other!==k||v.values.other!==j)continue;
    if(!['+','-'].includes(u.values.sense)||!['+','-'].includes(v.values.sense)||u.values.sense===v.values.sense)continue;
    if(edge.values.fin!==(u.values.sense==='+'?j:k))continue;
    pairs.push([j,k]);
   }
   if(pairs.length===1)ed.push([i,edge.values.node_id??null,...pairs[0]]);
  }
  if(ed.length)rows.push({faces:[a.face,b.face],nativeFaces:[a.idx,b.idx],body:a.body,edges:ed,names:[a.w,b.w]});
 }
 return rows;
}
const at=(b,t)=>[b.readUInt32LE(t-8),b.readUInt32LE(t-4),b.readUInt32LE(t)];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw);
 if(!W.has(h))continue;
 const pending=W.get(h),A=L.archive(raw);W.delete(h);
 const seen=new Set();
 const directory=A.ole?O.read(raw).entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const index=new Map(directory.map((entry,i)=>[entry.name,i]));
 for(const [n,E]of A.by){
  const m=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
  if(!m)continue;
  const cfg=Number(m[1]);
  const b=A.ole?Buffer.from(O.read(raw).stream(E)):z.inflateRawSync(raw.subarray(E.dataStart,E.dataStart+E.compSize),{maxOutputLength:E.size});
  if(!A.ole){assert.equal(b.length,E.size);assert.equal(Z.crc32(b),E.crc);}
  const hash=sha(b),slot=index.get(n);
  const work=pending.filter(q=>q.rfSHA256===hash&&q.stream===slot);
  for(const q of work){assert(!seen.has(q));seen.add(q);}
  if(!work.length)continue;
  const ent=A.exact('Config-'+cfg+'-Partition')??(cfg===0?A.exact('Partition'):null);
  if(!ent){for(const q of work)rows.push({...q,config:cfg,reason:'missing partition'});continue;}
  const rc=P.sections(A.read(ent),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
  if(rc.error){for(const q of work)rows.push({...q,config:cfg,reason:'partition sections refused'});continue;}
  const stages=[],fail=[];
  for(const [i,s] of rc.out.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),base=X.parse(bytes,true);
   if(base.error||!base.terminated||base.consumed!==base.total){fail.push([i,'parse']);continue;}
   const temp=[['base',base.nodes]];
   if(rc.out[i+1]?.kind==='deltas'){
    const D=delta(Buffer.from(rc.out[i+1].body),{bytes,parsed:base},X,(g,N)=>temp.push([g.id,[...N.values()]]));
    if(D.error||Object.keys(D.mismatch??{}).length){fail.push([i,'replay']);continue;}
   }
   for(const [j,ns] of temp){const [F,N]=inspect(ns);stages.push([[i,j],F,N]);}
  }
  for(const q of work){
   assert(compare(q.leftName,at(b,q.leftWordAt))&&compare(q.rightName,at(b,q.rightWordAt)));
   const find=(F,[f,s,o],kind='exact')=>F.filter(t=>{
    const w=t.w,k=w[2]>>>0;
    if(kind==='wrongOwner')return w[1]!==f&&k===s&&w[4]===o;
    if(kind==='wrongStamp')return w[1]===f&&k!==s&&w[4]===o;
    if(kind==='ordinalPlusOne')return w[1]===f&&k===s&&w[4]===o+1;
    return w[1]===f&&k===s&&w[4]===o;
   });
   const positive=[],ambiguity=[],bothButNoEdge=[];
   const controls={wrongLeftOwner:0,wrongRightOwner:0,wrongLeftStamp:0,wrongRightStamp:0,
                   leftOrdinalPlusOne:0,rightOrdinalPlusOne:0};
   let left=0,right=0,coincident=0;
   for(const [stage,F,N]of stages){
    const a=find(F,q.leftName),d=find(F,q.rightName);
    left+=Number(a.length>0);right+=Number(d.length>0);
    const joints=joined(a,d,N);
    if(a.length&&d.length){
     coincident++;
     if(!joints.length)bothButNoEdge.push(stage);
     else if(a.length===1&&d.length===1&&joints.length===1&&joints[0].edges.length===1)positive.push({stage,...joints[0]});
     else ambiguity.push([stage,a.length,d.length,joints]);
    }
    controls.wrongLeftOwner+=Number(joined(find(F,q.leftName,'wrongOwner'),d,N).length>0);
    controls.wrongRightOwner+=Number(joined(a,find(F,q.rightName,'wrongOwner'),N).length>0);
    controls.wrongLeftStamp+=Number(joined(find(F,q.leftName,'wrongStamp'),d,N).length>0);
    controls.wrongRightStamp+=Number(joined(a,find(F,q.rightName,'wrongStamp'),N).length>0);
    controls.leftOrdinalPlusOne+=Number(joined(find(F,q.leftName,'ordinalPlusOne'),d,N).length>0);
    controls.rightOrdinalPlusOne+=Number(joined(a,find(F,q.rightName,'ordinalPlusOne'),N).length>0);
   }
   rows.push({...q,config:cfg,states:stages.length,fail,left,right,coincident,positive,ambiguity,bothButNoEdge,controls});
  }
 }
 for(const q of pending)if(!seen.has(q))rows.push({...q,reason:'exact named RF archive not found'});
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.start-b.start)));
