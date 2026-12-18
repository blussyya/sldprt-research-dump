'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [reader,root,census]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const add=(o,k,n=1)=>o[k]=(o[k]??0)+n;
const key=n=>n.type+':'+n.name;
const known=new Map(),files=new Map(),expected=JSON.parse(execFileSync('xz',['-dc',census]));
const counts={},nodeBytes={},classes={},unresolved={},instances={};
for(const r of expected.rows){
 assert(r.terminated&&r.consumed===r.length);
 if(!files.has(r.file))files.set(r.file,new Map());
 const m=files.get(r.file);
 if(!m.has(r.configuration))m.set(r.configuration,[]);
 m.get(r.configuration).push(r);
}
function scan(raw,q){
 const x=XT.parse(raw,true);
 assert(!x.error&&x.terminated&&x.consumed===raw.length&&x.nodes.length===q.nodes);
 const totals={},types={},nodeById=new Map(x.nodes.map(n=>[n.index,n])),layout=createHash('sha256');
 let at=0,k=0,node=x.nodes[0],nativeFields=0;
 for(const s of x.spans){
  assert(s.start===at&&s.end>=s.start,s.start+' over or under '+at+' at '+s.label);
  const count=s.end-s.start;
  at=s.end;
  while(node&&s.start>=node.end)node=x.nodes[++k];
  const n=s.node?nodeById.get(s.node):null;
  if(n){
   assert(s.start>=n.start&&s.end<=n.end);
   add(totals,'nodeFields',count);
   add(types,key(n),count);
   nativeFields++;
  }else if(s.label==='schema_edit')add(totals,'schemaEdits',count);
  else if(node&&s.start>=node.start&&s.end<=node.end)add(totals,'nodeFraming',count);
  else add(totals,s.label==='terminator_index'||s.label==='node_type'?'terminator':'header',count);
  layout.update([s.start,s.end,s.label,s.kind??'',s.node?'field':'framing'].join(':')+'\n');
 }
 assert(at===raw.length);
 const missing={};
 for(const r of x.unresolved){
  const n=nodeById.get(r.from);
  assert(n);
  add(missing,key(n)+'.'+r.field);
 }
 const entities={};
 for(const n of x.nodes)add(entities,key(n));
 return {payload:q.payload,expanded:at,layoutSHA256:layout.digest('hex'),schema:x.header.schema,
  nodes:x.nodes.length,fields:nativeFields,widths:totals,classes:types,entityCounts:entities,missing};
}
for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,n)),d=hash(b),m=files.get(d);
 if(!m)continue;
 files.delete(d);
 const streams=P.streams(b);
 for(const [cfg,Q]of m){
  const suffix='Config-'+cfg+'-ResolvedFeatures';
  const names=Object.keys(streams).filter(k=>k===suffix||k.endsWith('/'+suffix));
  assert.equal(names.length,1);
  const stream=Buffer.from(streams[names[0]]);
  for(const q of Q){
   const raw=Buffer.concat(q.chunks.map(([at,end])=>z.inflateSync(stream.subarray(at+8,end))));
   assert.equal(hash(raw),q.payload);
   if(!known.has(q.payload))known.set(q.payload,scan(raw,q));
   const r=known.get(q.payload);
   for(const [k,n] of Object.entries(r.widths))add(counts,k,n);
   for(const [k,n] of Object.entries(r.classes))add(nodeBytes,k,n);
   for(const [k,n] of Object.entries(r.entityCounts))add(classes,k,n);
   for(const [k,n] of Object.entries(r.missing))add(unresolved,k,n);
   add(instances,q.payload);
  }
 }
}
assert(!files.size);
const byPayload=[...known.values()].sort((a,b)=>a.payload.localeCompare(b.payload))
 .map(r=>({...r,instances:instances[r.payload]}));
console.log(JSON.stringify({counts,nodeBytes,classes,unresolved,byPayload},null,2));
