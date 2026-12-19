'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,input]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),{build}=require(reader+'/src/brep/native');
const {dist}=require(reader+'/src/geom/eval');
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const targets=new Map(),rows=[],counts={};
for(const q of JSON.parse(fs.readFileSync(input))){
 if(!targets.has(q[0]))targets.set(q[0],new Map());
 const t=targets.get(q[0]);
 if(!t.has(q[1]))t.set(q[1],[]);
 t.get(q[1]).push(q);
}
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,rel)),h=createHash('sha256').update(raw).digest('hex');
 const req=targets.get(h);
 if(!req)continue;
 targets.delete(h);
 const idx=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),all=P.streams(raw,codec);
 for(const [i,qs]of req){
  const name=idx.streams.find(q=>q.id===i).name.replace(/-ResolvedFeatures$/,'-Partition');
  let model;
  try{
   const s=all[name]?name:name.split('/').at(-1);
   model=build(P.assemble(all,s,codec,{}).parsed);
  }catch{}
  if(!model){bump('unreadable',qs.length);continue;}
  const vertices=[...model.vertices.values()].map(x=>x.p);
  bump('records',qs.length);
  for(const [h,i,code,at,frame,P,len]of qs){
   const matching=Q=>vertices.filter(v=>dist(v,Q)<=1e-9).length;
   const rawHits=P.map(matching),miss=P.map(Q=>matching([Q[0]+1e-6,Q[1],Q[2]]));
   const [a,b]=rawHits;
   bump('atLeastOne',Boolean(a||b));
   bump('bothEndpoints',Boolean(a&&b));
   bump('bothUnique',a===1&&b===1);
   bump('perturbedPoint',miss.filter(Boolean).length);
   rows.push({file:h,stream:i,code,at,frame,vertexHits:rawHits,perturbed:miss});
  }
 }
}
if(targets.size)throw Error('Missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
