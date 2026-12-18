'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto'),z=require('node:zlib');
const [reader,root,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const want=new Map();
for(const r of JSON.parse(fs.readFileSync(report)).rows){
 if(!want.has(r.file))want.set(r.file,[]);
 want.get(r.file).push(r);
}
const rows=[];
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),d=createHash('sha256').update(raw).digest('hex');
 const group=want.get(d);if(!group)continue;
 want.delete(d);
 const original=P.streams(raw,codec);
 const all=Object.fromEntries(Object.entries(original).filter(([n])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates)/i.test(n)));
 const p0=P.extractPrimary(raw,all,codec);
 for(const r of group){
  const C=Object.entries(original).filter(([n])=>/(?:^|\/)CMgr$/i.test(n));
  if(C.length!==1)throw Error('expected one CMgr stream');
  const b=C[0][1],a=r.componentAt;
  if(b.readUInt32LE(r.start-4)!==r.count||b.readUInt32LE(a+7)!==r.first||b.readUInt32LE(a+11)!==r.second||b[a+3]!==r.mode||
     !b.subarray(a+43,a+59).equals(Buffer.alloc(16,255)))throw Error('direct extraction differs');
  const names=p0.candidates.filter(n=>Number(n.match(/(?:^|\/)Config-(\d+)/)?.[1])===r.config);
  if(names.length!==1){rows.push({...r,status:'unmappedConfiguration'});continue;}
  const parsed=P.assemble(all,names[0],codec,{}).parsed;
  if(parsed.error){rows.push({...r,status:'unreadConfiguration'});continue;}
  const N=new Map(parsed.nodes.map(n=>[n.index,n])),keys=new Map(),solid=parsed.nodes.filter(n=>n.type===12&&n.values.body_type===1);
  for(const n of parsed.nodes)if(n.type===81&&N.get(n.values.owner)?.values.body_type===1){
   const x=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
   if(x!=='ATOM_ID_2001')continue;
   const num=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(num.length===1)keys.set(num[0],n.values.owner);
  }
  rows.push({...r,status:'tested',nativeSolidCount:solid.length,annotated:keys.size,
             firstMatch:keys.has(r.first),secondMatch:keys.has(r.second),
             headCountMatches:r.count===solid.length,
             firstShiftMatches:[-2,2].map(off=>keys.has(b.readUInt32LE(a+7+off))),
             secondShiftMatches:[-2,2].map(off=>keys.has(b.readUInt32LE(a+11+off)))});
 }
}
if(want.size)throw Error('unread files');
let counts={};
for(const row of rows){
 counts[row.status]=(counts[row.status]??0)+1;
 for(const k of ['firstMatch','secondMatch','headCountMatches']){
  if(row[k])counts[k]=(counts[k]??0)+1;
 }
}
counts.firstShiftMatches=rows.reduce((n,r)=>n+(r.firstShiftMatches??[]).filter(Boolean).length,0);
counts.secondShiftMatches=rows.reduce((n,r)=>n+(r.secondShiftMatches??[]).filter(Boolean).length,0);
console.log(JSON.stringify({counts,rows},null,1));
