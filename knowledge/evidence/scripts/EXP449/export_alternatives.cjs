'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const src=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(src,'parasolid/partition')),X=require(path.join(src,'step/export'));
const reader=path.resolve(process.argv[3]),rows=fs.readFileSync(path.join(reader,'choices.jsonl'),'utf8').trim().split('\n').map(x=>JSON.parse(x));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
fs.mkdirSync(path.join(reader,'alternatives'),{recursive:true});
for(const r of rows){
 const f=fs.readFileSync(path.join(reader,'parts',r.id+'.sldprt')),all=P.streams(f,codec);
 const native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 for(const n of r.partitionIDs){
  const key=Object.keys(native).find(x=>new RegExp('(?:^|/)Config-'+n+'-Partition$','i').test(x));
  try{
   const {parsed}=P.assemble(native,key,codec,{});
   if(parsed.error||!parsed.nodes.some(r=>r.type===14))throw Error('no part faces');
   const out=X.toSTEP(parsed,{name:'alternative'}),dest=path.join(reader,'alternatives',r.id+'-'+n+'.step');
   fs.writeFileSync(dest,out.text);
   console.log(JSON.stringify([r.id,n,r.active.includes(n),out.report.nativeFaces,out.report.bodies]));
  }catch(e){console.log(JSON.stringify([r.id,n,r.active.includes(n),null,null]));}
 }
}
