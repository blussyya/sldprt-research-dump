'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,reader,witness]=process.argv.slice(2).map(q=>p.resolve(q));
const P=require(reader+'/src/parasolid/partition'),H=require(reader+'/src/container/history');
const W=new Map(),rows=[];
for(const q of JSON.parse(fs.readFileSync(witness)).rows){
 if(q.writer!==8000)continue;
 if(!W.has(q.h))W.set(q.h,[]);
 W.get(q.h).push(q.pass);
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
 if(!file.toLowerCase().endsWith('.sldprt'))continue;
 const b=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(b).digest('hex').slice(0,8);
 if(!W.has(h))continue;
 const S=P.streams(b),q=H.saved(Object.keys(S),k=>S[k]);
 const builds=q.history.filter(e=>e.version===8000&&e.date).map(e=>e.date.year*1000+e.date.day);
 const matches=W.get(h);
 rows.push({h,builds,matches:matches.length,passes:matches.filter(Boolean).length});
 W.delete(h);
}
if(W.size)throw Error('missing file');
console.log(JSON.stringify(rows,null,1));
