'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const {Reader}=require(S+'/EXP079/archive.js');
require(S+'/EXP079/classes.js');
const {readConfig0}=require(S+'/EXP079/config0.js');
Reader.prototype.skipToObject=function(){throw Error('nonsequentialReader');};
const hash=b=>createHash('sha256').update(b).digest('hex'), wanted=new Map(),out=[];
for(const row of JSON.parse(fs.readFileSync(IN)).rows){
 const a=wanted.get(row.h)??new Map(),w=a.get(row.i)??[];
 w.push(row);a.set(row.i,w);wanted.set(row.h,a);
}
for(const name of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,name)),h=hash(raw),rows=wanted.get(h);
 if(!rows)continue;wanted.delete(h);
 const o=Z.isOLE2(raw)?O.read(raw):null,phys=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 for(const [i,q] of rows){
  const e=phys[i];assert(/(?:^|\/)Config-\d+-ResolvedFeatures$/i.test(e.name));
  const b=o?Buffer.from(o.stream(e)):zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  if(!o){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
  for(const t of q)assert.equal(t.rfSHA256,hash(b));
  const legacy=b.readUInt16LE(2)===65535;
  const c=phys.find(v=>v.name===e.name.replace(/-ResolvedFeatures$/i,''));
  let previous=null,baseResult='missingOrdinaryConfig';
  if(c){
   assert(/(?:^|\/)Config-\d+$/i.test(c.name));
   const C=o?Buffer.from(o.stream(c)):zlib.inflateRawSync(raw.subarray(c.dataStart,c.dataStart+c.compSize),{maxOutputLength:Math.max(1,c.size)});
   if(!o){assert.equal(C.length,c.size);assert.equal(Z.crc32(C),c.crc);}
   try{const x=readConfig0(C);baseResult=x.end?'completeDeclared':'incomplete';if(x.end)previous=x;}catch{baseResult='typedRegistryStopped';}
  }
  const start=legacy?previous?.next:b.readUInt32LE(0);
  const independentBase=previous!==null&&previous.next===start;
  if(legacy&&!independentBase){out.push({h,i,legacy,reason:'noIndependentStart',baseResult,rows:q.map(x=>x.a)});continue;}
  const pre=independentBase?Object.fromEntries([...previous.r.classes].map(([i,c])=>[i,c.name])):{};
  const r=new Reader(b,start,pre);
  r.legacy=legacy;r.p=legacy?0:4;
  let stop='closed';
  try{
   const n=r.count();assert(n<50000);
   for(let j=0;j<n;j++){
    const obj=r.object('top');
    if(!obj?.class)throw Error('notTopObject');
   }
   if(b.length-r.p>2)throw Error('trailing');
  }catch(e){
   const s=String(e.message);stop=s.startsWith('unknown class index')?'undefinedPreloadedClass':
    s==='nonsequentialReader'?'nonsequentialReader':s.startsWith('no reader for')?'undefinedTypedReader':'otherKnownBreak';
  }
  assert(r.p<=b.length);
  const checks=q.map(x=>{
    const [,,p,t]=x.candidates[0];
    return {a:x.a,targets:[p+38,t+38],reached:[p+38,t+38].map(v=>v<=r.p)};
  });
  out.push({h,i,legacy,baseResult,independentBase,start:r.start,stop:r.p,objects:r.objects.size,reason:stop,checks});
 }
}
assert.equal(wanted.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i)));
