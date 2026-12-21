'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [S,frames,raw]=process.argv.slice(2).map(p=>path.resolve(p));
const {Reader}=require(S+'/EXP079/archive');
require(S+'/EXP079/classes');
const wanted=new Map();
for(const q of JSON.parse(fs.readFileSync(frames,'utf8')).rows){
 if(q[2]!==10000&&q[2]!==12000)continue;
 const k=q[0]+':'+q[1],a=wanted.get(k)??[];
 a.push(q);wanted.set(k,a);
}
const d=b=>createHash('sha256').update(b).digest('hex');
const u=(b,p)=>b.readUInt16LE(p);
function earlier(b,end,needle,n){
 const found=[];
 for(let p=b.indexOf(needle);p>=0&&p+needle.length<=end;p=b.indexOf(needle,p+1)){
   const count=[];
   if(p>=2&&u(b,p-2)===n)count.push([-2,2]);
   if(p>=4&&b.readUInt32LE(p-4)===n)count.push([-4,4]);
   if(p>=6&&u(b,p-6)===65535&&b.readUInt32LE(p-4)===n)count.push([-6,6]);
   if(p>=30&&b.readUInt32LE(p-28)===n)count.push([-28,4]);
   found.push([p,count]);
 }
 return found;
}
function storedIDs(b,a,z){
 const A=[];
 for(let p=a;p<z;){
   const q=u(b,p);p+=2;
   if(q===32767){A.push(b.readUInt32LE(p));p+=4;}
   else{assert(q>0&&q<32767);A.push(q);}
   assert(p<=z);
 }
 return A;
}
function seed(b,start){
 const out={};
 for(const [name,role]of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
   const needle=Buffer.from(name);
   const a=b.indexOf(needle),p=a-6;
   if(p>=0&&u(b,p)===65535&&u(b,p+2)===1&&u(b,p+4)===name.length){
      const t=u(b,a+needle.length),k=t&32767;
      if(t>=32768&&t!==65535&&k<start)out[k]=role;
   }
 }
 return out;
}
function forward(b,start,pre,legacy){
 const r=new Reader(b,start,{...pre}),accepted=[],registeredObjects=[],trail=[];let leaf=null;
 r.p=4;r.legacy=legacy;
 r.skipToObject=()=>{throw Error('strict parse cannot skip');};
 const base=Reader.prototype.object;
 r.object=function(where){
     const p=this.p,tag=u(this.b,p),next=this.next,c=this.classes.size,o=this.objects.size;
     let q;
     try{q=base.call(this,where);}
     catch(e){if(!leaf)leaf=[p,tag,where,this.p];throw e;}
     if(q?.ref!==undefined&&!q.class){
         const actual=this.objects.get(q.ref);
         if(!(tag>0&&tag<32767&&this.p===p+2&&q.ref===tag&&this.next===next&&
               this.classes.size===c&&this.objects.size===o&&(tag<start||actual?.end<=p)))
            {if(!leaf)leaf=[p,tag,where,this.p];throw Error('unproven reference word');}
         accepted.push([p,tag,tag<start?'preloaded':'allocated',where==='top']);
     }else if(q?.end!==undefined)registeredObjects.push(q);
     return q;
 };
 const count=r.u16();
 let stop='completed',n=0,stopAt=null;
 for(let i=0;i<count;i++){
    stopAt=r.p;
    try{
       const x=r.object('top');
       trail.push([stopAt,r.p,x?.class??null,x?.index??null]);
       n++;stopAt=null;
    }catch(e){stop=e.message.split(' at ')[0];break;}
 }
 return {r,accepted,registeredObjects,stop,stopAt,n,count,trail,leaf};
}
function verifyTypedLists(r,ids,before){
 const out=[];
 for(const x of r.registeredObjects){
    const v=x.items??x.objects??x.children;
    if(x.end>before||!Array.isArray(v))continue;
    if(v.length===ids.length&&v.every((y,j)=>y?.ref===ids[j]))
       out.push([x.at,x.end,x.index,x.class,'withoutNull']);
    if(v.length===ids.length+1&&v[0]===null&&v.slice(1).every((y,j)=>y?.ref===ids[j]))
       out.push([x.at,x.end,x.index,x.class,'withNull']);
 }
 return out;
}
const proof=[];
for(const line of fs.readFileSync(raw,'utf8').trim().split('\n')){
 const [h,code,ss]=JSON.parse(line);
 for(const [i,name,text]of ss){
   const k=h+':'+i,lists=wanted.get(k);
   if(!lists)continue;wanted.delete(k);
   assert(name.endsWith('-ResolvedFeatures'));
   const b=Buffer.from(text,'base64'),start=b.readUInt32LE(0);
   assert(u(b,2)!==65535&&start>0&&start<32767);
   const pre=seed(b,start);
   const results=[false,true].map(legacy=>{
      const run=forward(b,start,pre,legacy);
      const C=lists.map(([, ,c,a,z,n,end,footer,short,long,hash])=>{
          const ids=storedIDs(b,a,end);assert(n===ids.length+1);
          assert(code===c&&d(b.subarray(a-2,end))===hash);
          const T=ids.map(i=>{
             const o=run.r.objects.get(i);
             return [i,o?.end!==undefined&&o.end<=a?[o.at,o.end,o.class]:null,run.r.classes.get(i)?.name??null];
          });
          const prior=earlier(b,a-2,b.subarray(a-2,end),n);
          const zeroFree=earlier(b,a-2,b.subarray(a,end),n-1);
          return {a,end,z,targets:T,earlierNullAndRefs:prior,earlierOnlyRefs:zeroFree,
                  earlierTypedLists:verifyTypedLists(run,ids,a)};
      });
      return {legacy,count:run.count,complete:run.n,next:run.r.next,reached:run.r.p,stop:run.stop,stopAt:run.stopAt,
        failedWord:run.stopAt===null?null:u(b,run.stopAt),blockedLeaf:run.leaf,accepted:run.accepted,completedObjects:run.registeredObjects.length,
        top:run.trail,lists:C};
   });
   proof.push({h,i,code,start,rfSHA256:d(b),results});
 }
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(proof.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)));
