'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,S,ROOT,NET,G]=process.argv.slice(2).map(x=>path.resolve(x));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=b=>createHash('sha256').update(b).digest('hex');
const targets=JSON.parse(fs.readFileSync(G));
for(const [group,bases] of [['original',['test files original','test files online','test files new'].map(x=>path.join(ROOT,x))],['net',[NET]]]){
 const wanted=new Map();
 const orig=new Map();
 for(const [h,i,c,a,z] of targets.original){const v=orig.get(h)??[];v.push([i,c,a,z]);orig.set(h,v);}
 for(const x of targets[group+'Clocks']){
   if(group==='original'&&!orig.has(x.file))continue;
   const a=wanted.get(x.file)??[];a.push([x.stream,x.code,x.stampAt]);wanted.set(x.file,a);
 }
 const seen=new Set();
 for(const base of bases)for(const f of fs.readdirSync(base,{recursive:true}).sort()){
   if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
   const b=fs.readFileSync(path.join(base,f)),h=H(b);
   if(seen.has(h)||!wanted.has(h))continue;
   seen.add(h);
   const A=L.archive(b),o=M.isOLE2(b)?O.read(b):null,E=o?o.entries.filter(e=>e.type===2):M.readDirectory(b);
   const normalized=e=>e.name.replace(/^Contents\//i,'').toLowerCase();
   const nd=E.filter(e=>normalized(e)==='cmgr'),nh=E.filter(e=>normalized(e)==='cmgrhdr2');
   assert.equal(nd.length,1);assert.equal(nh.length,1);
   function byte(e){
     const q=o?Buffer.from(o.stream(e)):inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
     assert.equal(q.length,e.size);if(!o)assert.equal(M.crc32(q),e.crc);return q;
   }
   const actual=E.indexOf(nd[0]),data=byte(nd[0]),head=byte(nh[0]);
   assert(wanted.get(h).every(([i,c])=>i===actual&&A.code===c));
   console.log(JSON.stringify([group,h,A.code,actual,orig.get(h)??[],wanted.get(h),data.toString('base64'),head.toString('base64')]));
 }
 if(group==='original')assert.equal(seen.size,wanted.size);
}
