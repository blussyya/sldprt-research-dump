'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [S,input,witness]=process.argv.slice(2).map(x=>path.resolve(x));
const {Reader}=require(S+'/EXP079/archive');
require(S+'/EXP079/classes');
const expected=new Map(),out=[];
for(const q of JSON.parse(fs.readFileSync(witness))){
 const k=q.h+':'+q.i;
 expected.set(k,[...(expected.get(k)??[]),q]);
}
for(const line of fs.readFileSync(input,'utf8').trim().split('\n')){
 const [h,code,streams]=JSON.parse(line);
 for(const [i,n,w] of streams){
   const key=h+':'+i,rows=expected.get(key);
   if(!rows)continue;
   expected.delete(key);
   const b=Buffer.from(w,'base64'),dg=createHash('sha256').update(b).digest('hex');
   assert(n.endsWith('-ResolvedFeatures')&&rows.every(q=>q.code===code&&q.sourceSHA256===dg));
   function u16(a){return b.readUInt16LE(a);}
   const declared=u16(2)!==65535,intro=declared?b.readUInt32LE(0):null;
   assert(declared&&intro===rows[0].firstLE32&&intro>0&&intro<32768);
   const pre={};
   for(const [name,role] of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
      const a=b.indexOf(Buffer.from(name)),p=a-6;
      if(p<0||a+name.length+2>b.length||u16(p)!==65535||u16(p+2)!==1||u16(p+4)!==name.length)continue;
      const t=u16(a+name.length),id=t&32767;
      if(t>=32768&&t!==65535&&id<intro)pre[id]=role;
   }
   const r=new Reader(b,intro,pre);
   r.p=4;r.legacy=false;
   r.skipToObject=()=>{throw Error('strict registration pass cannot skip');};
   let stop='complete',complete=0;
   try{
    const total=r.u16();
    for(let j=0;j<total;j++){
       const x=r.object('top');
       if(x&&!x.class)throw Error('unresolved top reference');
       complete++;
    }
   }catch(e){stop=e.message.split(' at ')[0];}
   const v=rows.map(q=>{
      const a=q.z-40,literal=q.sourceClass;
      assert(q.z-q.a===170&&u16(a)===q.copiedTag&&literal<a);
      const c=r.classes.get(u16(a)&32767);
      const own=[...r.objects.values()].find(x=>x.at===literal);
      const use=[...r.objects.values()].find(x=>x.at===a);
      return [a,q.copiedTag,literal,c?.name??null,own?.class??null,use?.class??null];
   });
   out.push({h,i,code,intro,stop,complete,reached:r.p,classes:r.classes.size,objects:r.objects.size,rows:v});
 }
}
assert.equal(expected.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)));
