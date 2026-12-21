'use strict';
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const [scripts,input,witness]=process.argv.slice(2).map(x=>path.resolve(x));
const {Reader}=require(scripts+'/EXP079/archive');
require(scripts+'/EXP079/classes');
const active=new Map();
for(const q of JSON.parse(fs.readFileSync(witness)).matches){
 const k=q.slice(0,2).join(':'),v=active.get(k)??[];
 v.push(q);active.set(k,v);
}
const out=[];
for(const line of fs.readFileSync(input,'utf8').trim().split('\n')){
 const [h,code,streams]=JSON.parse(line);
 for(const [i,n,w]of streams){
   const rows=active.get(h+':'+i);
   if(!rows)continue;
   assert(n.endsWith('-ResolvedFeatures')&&code===9000);
   active.delete(h+':'+i);
   const b=Buffer.from(w,'base64');
   const declared=u16(2)!==65535;
   function u16(a){return b.readUInt16LE(a);}
   const intro=declared?b.readUInt32LE(0):null;
   const pre={};
   const known=[['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']];
   for(const [name,role]of known){
      const a=b.indexOf(Buffer.from(name)),p=a-6;
      if(p<0||u16(p)!==65535||u16(p+2)!==1||u16(p+4)!==name.length)continue;
      const tag=u16(a+name.length);
      if(tag>=32768&&tag!==65535&&(!declared||(tag&32767)<intro))pre[tag&32767]=role;
   }
   const reader=new Reader(b,intro??4096,pre);
   reader.p=declared?4:0;reader.legacy=!declared;
   reader.skipToObject=()=>{throw Error("strict registration pass cannot skip");};
   let stop='complete',complete=0;
   try{
     const count=reader.u16();
     for(let k=0;k<count;k++){
       const x=reader.object('top');
       if(x&&!x.class)throw Error('unresolved top reference');
       complete++;
     }
   }catch(e){stop=e.message.split(' at ')[0];}
   const report=rows.map(q=>{
      const tagAt=q[6]-2;
      const cs=reader.classes.get(u16(tagAt)&32767),registered=[...reader.classes.values()].filter(x=>x.name==='moFromEndSpec_c');
      const lit=[...reader.objects.values()].find(o=>o.at===q[8][0][0]);
      const obj=[...reader.objects.values()].find(o=>o.at===tagAt);
      return [tagAt,u16(tagAt),q[8][0][0],cs?.name??null,registered.map(c=>c.index),lit?.index??null,obj?.class??null];
   });
   out.push({h,i,code,intro,legacy:!declared,stop,complete,reached:reader.p,report,allocations:reader.objects.size,classAllocations:reader.classes.size});
 }
}
assert.equal(active.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)));
