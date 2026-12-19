'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,ranges]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},Q=new Map(),O=[],catalog=[];
for(const row of JSON.parse(z.gunzipSync(fs.readFileSync(ranges)))){
 const d=row[0];
 if(!Q.has(d))Q.set(d,[]);
 Q.get(d).push(row);
}
const date=r=>r?.date?(r.date.year*1000+r.date.day):null;
const shifts=[-4,-2,-1,0,1,2,4];
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,file)),d=createHash('sha256').update(raw).digest('hex');
 if(!Q.has(d))continue;
 const rows=Q.get(d);Q.delete(d);
 const all=P.streams(raw,codec),names=Object.keys(all),CM=names.filter(k=>/(?:^|\/)CMgr$/i.test(k));
 if(CM.length!==1)throw Error('not a unique CMgr');
 const b=Buffer.from(all[CM[0]]),saved=H.saved(names,k=>all[k]),creation=saved.history.filter(r=>r.created);
 const history=saved.history.map(r=>[r.version,date(r)]);
 catalog.push({file:d,pairs:history});
 for(const [file,stream,code,config,order,_,a0,b0,a,copy]of rows){
  if(a+45>b.length)continue;
  const v=shifts.map(k=>b.readUInt32LE(a+25+k));
  const stamp=shifts.map(k=>b.readUInt32LE(a+37+k));
  const stored=[v[3],stamp[3]];
  const first=saved.history[0],last=saved.history.at(-1);
  const a1=creation[0];
  const W=creation.length===1?[a1.version,date(a1)]:null;
  const covers=x=>x?.length===2&&stored.every((n,i)=>n===x[i]);
  O.push({file,stream,code,config,order,at:a,copy,stored,
          markedCreation:W,first:first?[first.version,date(first)]:null,last:last?[last.version,date(last)]:null,
          versionMatchesCurrent:stored[0]===code,createdMatch:covers(W),anyHistory:history.some(covers),
          shiftedAny:shifts.map((_,i)=>history.some(([n,t])=>n===v[i]&&t===stamp[i])),
          candidates:shifts.map((_,i)=>[v[i],stamp[i]]),
          shiftedCreation:W?shifts.map((_,i)=>v[i]===W[0]&&stamp[i]===W[1]):null,
          separatePossible:[W?shifts.map((_,i)=>v[i]===W[0]):null,W?shifts.map((_,i)=>stamp[i]===W[1]):null]});
 }
}
console.log(JSON.stringify({shifts,catalog,missing:[...Q.keys()],rows:O.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)},null,1));
