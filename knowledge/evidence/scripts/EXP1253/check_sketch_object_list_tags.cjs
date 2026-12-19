'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const {readConfig0}=require('../EXP079/config0.js');
const {streams}=require(reader+'/src/parasolid/partition');
const wanted=new Map(),seen=new Set(),rows=[],counts={};
const add=(k,n=1)=>(counts[k]=(counts[k]??0)+n);
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 if(!wanted.has(q.file))wanted.set(q.file,new Map());
 const R=wanted.get(q.file);
 if(!R.has(q.stream))R.set(q.stream,[]);
 R.get(q.stream).push(q);
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(b).digest('hex'),k=h.slice(0,8),R=wanted.get(k);
 if(!R||seen.has(k))continue;
 seen.add(k);
 const m=JSON.parse(zip.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=streams(b);
 for(const [i,Q]of R){
  const name=m.streams.find(s=>s.id===i).name,config=name.replace(/-ResolvedFeatures$/i,''),B=S[config],A=S[name];
  if(!B)continue;
  let r;
  try{r=readConfig0(B);}catch{continue;}
  if(!r.end)continue;
  const legacy=A.readUInt16LE(2)===65535;
  if(!legacy&&r.next!==A.readUInt32LE(0))continue;
  for(const q of Q){
   add('checkedConfigurationArchive');
   const type=r.r.classes.get(q.tag&0x7fff)?.name??null;
   add(type===null?'untypedTag':type);
   if(type!=='suObList')continue;
   rows.push({file:k,stream:i,code:q.code,at:q.a+14,tag:q.tag,configurationEnd:r.next,
              regionsAt:q.regionWidth===4?q.region:null});
  }
 }
}
if(seen.size!==wanted.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
