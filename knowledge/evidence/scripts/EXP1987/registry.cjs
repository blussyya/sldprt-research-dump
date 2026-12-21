'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [S,input,witness]=process.argv.slice(2).map(x=>path.resolve(x));
const {Reader}=require(S+'/EXP079/archive');
require(S+'/EXP079/classes');
const state=r=>[r.next,r.classes.size,r.objects.size];
function closedReference(r,at,t,x,before){
  if(t<=0||t>=0x7fff||x?.ref!==t||r.p!==at+2)return false;
  if(!state(r).every((n,i)=>n===before[i]))return false;
  return t<r.start?'preloaded':r.objects.has(t)?'local':false;
}
for(const [tag,intro,exists,expect] of [[3,5,false,'preloaded'],[7,5,true,'local'],[7,5,false,false],[0x7fff,5,false,false]]){
  const b=Buffer.alloc(6);b.writeUInt16LE(tag);b.writeUInt32LE(3,2);
  const r=new Reader(b,intro,{});
  if(exists)r.objects.set(tag,{index:tag});
  const s=state(r),x=r.object('control');
  assert.equal(closedReference(r,0,tag,x,s),expect);
}
const unchanged=new Reader(Buffer.from([3,0]),5,{});
const before=state(unchanged),link=unchanged.object('control');
unchanged.next++;
assert.equal(closedReference(unchanged,0,3,link,before),false);
const expect=new Map(),out=[];
for(const q of JSON.parse(fs.readFileSync(witness))){
  const k=q.h+':'+q.i;expect.set(k,[...(expect.get(k)??[]),q]);
}
function run(b,rows,guard){
 const u=a=>b.readUInt16LE(a),intro=b.readUInt32LE(0);
 assert(u(2)!==65535&&intro>0&&intro<32768);
 const pre={};
 for(const [name,role]of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
  const a=b.indexOf(Buffer.from(name)),p=a-6;
  if(p<0||a+name.length+2>b.length||u(p)!==65535||u(p+2)!==1||u(p+4)!==name.length)continue;
  const t=u(a+name.length),id=t&32767;
  if(t>=32768&&t!==65535&&id<intro)pre[id]=role;
 }
 const r=new Reader(b,intro,pre);
 r.p=4;r.legacy=false;
 r.skipToObject=()=>{throw Error('strict registration pass cannot skip');};
 let stop='complete',complete=0,refs=[],block=null;
 try{
  const count=r.u16();
  for(let j=0;j<count;j++){
    const at=r.p,t=u(at),s=state(r),x=r.object('top');
    if(x&&!x.class){
      const mode=guard?closedReference(r,at,t,x,s):false;
      if(!mode){block=[at,t,r.p-at];throw Error('unresolved top reference');}
      refs.push([at,t,mode]);
    }
    if(!x)assert(t===0&&r.p===at+2&&state(r).every((n,i)=>n===s[i]));
    complete++;
  }
 }catch(e){stop=e.message.split(' at ')[0];}
 const candidates=rows.map(q=>{
   const at=q.z-40,kind=r.classes.get(u(at)&32767),literal=[...r.objects.values()].find(n=>n.at===q.sourceClass);
   const use=[...r.objects.values()].find(n=>n.at===at);
   assert.equal(u(at),q.copiedTag);
   const heard=Boolean(kind?.name==='moFromEndSpec_c'&&literal?.class===kind.name&&literal.end===q.sourceBodyEnd&&
       use?.class===kind.name&&use.end===at+38);
   return [at,q.copiedTag,q.sourceClass,kind?.name??null,literal?.class??null,use?.class??null,heard];
 });
 return {intro,stop,complete,reached:r.p,classes:r.classes.size,objects:r.objects.size,refs,block,candidates};
}
for(const l of fs.readFileSync(input,'utf8').trim().split('\n')){
 const [h,code,streams]=JSON.parse(l);
 for(const [i,n,w]of streams){
   const k=h+':'+i,rows=expect.get(k);
   if(!rows)continue;expect.delete(k);
   const b=Buffer.from(w,'base64'),dg=createHash('sha256').update(b).digest('hex');
   assert(n.endsWith('-ResolvedFeatures')&&rows.every(q=>q.code===code&&q.sourceSHA256===dg));
   out.push({h,i,code,strict:run(b,rows,false),referenceAware:run(b,rows,true)});
 }
}
assert.equal(expect.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)));
