'use strict';
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [scripts,input,witness,older]=process.argv.slice(2).map(x=>path.resolve(x));
const {Reader,READ}=require(scripts+'/EXP079/archive');
require(scripts+'/EXP079/classes');
const digest=b=>createHash('sha256').update(b).digest('hex');

function registry(r){
 return [r.next,r.classes.size,r.objects.size];
}
function one(r,where,history){
 const p=r.p,raw=r.b.readUInt16LE(p),before=registry(r);
 const q=Reader.prototype.object.call(r,where);
 if(q?.ref!==undefined&&!q.class){
    const unchanged=registry(r).every((v,j)=>v===before[j]);
    if(!(raw>0&&raw<0x7fff&&q.ref===raw&&r.p===p+2&&unchanged))
        throw Error('reference is not an allocation-free raw short word');
    const local=r.objects.has(raw);
    if(raw>=r.start&&!local)
        throw Error('unresolved short reference at or above archive start');
    history.push([p,raw,local?'registered-local':'below-start',where==='top']);
 }
 return q;
}
function use(r,h){
 r.object=function(where){return one(this,where,h);};
 r.skipToObject=()=>{throw Error('strict registration pass cannot skip');};
}
const controls={};
{
 const p=new Reader(Buffer.from([4,0]),8), h=[];
 use(p,h);
 assert.deepEqual(p.object('top'),{ref:4});
 assert.deepEqual(registry(p),[8,0,0]);assert.deepEqual(h,[[0,4,'below-start',true]]);
 controls.belowStart=true;
}
for(const k of [8,9,0x7ffe]){
 const b=Buffer.alloc(2);b.writeUInt16LE(k);
 const r=new Reader(b,8);use(r,[]);
 assert.throws(()=>r.object('top'),/unresolved short reference/);
 assert.deepEqual(registry(r),[8,0,0]);assert.equal(r.p,2);
}
controls.unresolvedAtOrAboveStart=true;
{
 const r=new Reader(Buffer.from([8,0]),8),h=[];
 r.objects.set(8,{class:'test already registered',index:8});r.next=9;
 use(r,h);
 assert.deepEqual(r.object('top'),{ref:8});
 assert.deepEqual(registry(r),[9,0,1]);assert.deepEqual(h,[[0,8,'registered-local',true]]);
 controls.registeredLocal=true;
}
{
 // An unknown 32-bit reference is not the two-byte case even when its value is below start.
 const r=new Reader(Buffer.from([255,127,4,0,0,0]),8);use(r,[]);
 assert.throws(()=>r.object('top'),/not an allocation-free raw short word/);
 assert.deepEqual(registry(r),[8,0,0]);assert.equal(r.p,6);
 controls.extendedRefRejected=true;
}
{
 // An apparent class word must go through the actual class reader. A
 // successful allocation is not reclassified as an unresolved reference.
 const name='EXP1986Control';
 assert(!READ[name]);READ[name]=(r)=>r.expect(37,r.u8(),'synthetic body');
 const a=new Reader(Buffer.from([3,128,37]),8,{3:name}),h=[];
 use(a,h);
 const q=a.object('top');
 assert.equal(q.class,name);assert.equal(q.index,8);assert.equal(a.p,3);
 assert.deepEqual(registry(a),[9,0,1]);assert.deepEqual(h,[]);
 delete READ[name];
 controls.classAllocationNotReference=true;
}
{
 const name='EXP1986CountedControl';
 assert(!READ[name]);READ[name]=(r)=>r.expect(37,r.u8(),'synthetic counted body');
 const r=new Reader(Buffer.from([3,0,4,0,3,128,37,8,0]),8,{3:name}),h=[];
 use(r,h);
 const n=r.u16(),values=[];
 for(let j=0;j<n;j++)values.push(r.object('top'));
 assert.equal(values[1].class,name);
 assert.deepEqual(h,[[2,4,'below-start',true],[7,8,'registered-local',true]]);
 assert.deepEqual(registry(r),[9,0,1]);assert.equal(r.p,r.b.length);
 delete READ[name];
 controls.countedReferenceAllocationReferenceSequence=true;
}
const active=new Map();
for(const q of JSON.parse(fs.readFileSync(witness)).matches){
 const k=q.slice(0,2).join(':'),v=active.get(k)??[];
 v.push(q);active.set(k,v);
}
const prior=new Map(JSON.parse(fs.readFileSync(older)).streams.map(r=>[r.h+':'+r.i,r.reader]));
const out=[];
for(const line of fs.readFileSync(input,'utf8').trim().split('\n')){
 const [h,code,streams]=JSON.parse(line);
 for(const [i,n,w]of streams){
   const key=h+':'+i, rows=active.get(key),old=prior.get(key);
   if(!rows)continue;
   assert(n.endsWith('-ResolvedFeatures')&&code===9000&&old);
   active.delete(key);prior.delete(key);
   const b=Buffer.from(w,'base64');
   const intro=b.readUInt32LE(0);
   assert(intro===old.intro&&intro>=1&&intro<0x7fff&&b.readUInt16LE(2)!==65535);
   assert(rows.every(q=>q[3]===digest(b)));
   const pre={};
   for(const [name,role]of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
      const a=b.indexOf(Buffer.from(name)),p=a-6;
      if(p<0||b.readUInt16LE(p)!==65535||b.readUInt16LE(p+2)!==1||b.readUInt16LE(p+4)!==name.length)continue;
      const tag=b.readUInt16LE(a+name.length);
      if(tag>=32768&&tag!==65535&&(tag&32767)<intro)pre[tag&32767]=role;
   }
   const walk=aware=>{
     const r=new Reader(b,intro,{...pre});r.p=4;r.legacy=false;
     r.skipToObject=()=>{throw Error('strict registration pass cannot skip');};
     const accepted=[];
     if(aware)use(r,accepted);
     let stop='completeCount',complete=0,failAt=null;
     const count=r.u16();assert(count>0);
     for(let j=0;j<count;j++){
       failAt=r.p;
       try{
         const q=r.object('top');
         if(!aware&&q&&!q.class)throw Error('unresolved top reference');
         complete++;failAt=null;
       }catch(e){stop=aware?e.message.replace(/ at (?:\d.*|$)/,''):e.message.split(' at ')[0];break;}
     }
     const report=rows.map(q=>{
       const tagAt=q[6]-2,literalAt=q[8][0][0],word=b.readUInt16LE(tagAt);
       const C=r.classes.get(word&32767);
       const lit=[...r.objects.values()].find(o=>o.at===literalAt);
       const target=[...r.objects.values()].find(o=>o.at===tagAt);
       const completeAt=o=>o?.end!==undefined?[o.class,o.index,o.at,o.end]:null;
       return {tagAt,literalAt,word,allocatedClass:C?.name??null,literal:completeAt(lit),target:completeAt(target)};
     });
     return {count,complete,stop,failAt,failWord:failAt===null?null:b.readUInt16LE(failAt),reached:r.p,allocations:r.objects.size,classAllocations:r.classes.size,
             accepted,report};
   };
   const strict=walk(false),aware=walk(true);
   assert(strict.complete===old.complete&&strict.reached===old.reached&&strict.stop===old.stop);
   out.push({h,i,code,intro,strict,aware});
 }
}
assert.equal(active.size,0);assert.equal(prior.size,0);
console.log(JSON.stringify({controls,streams:out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)}));
