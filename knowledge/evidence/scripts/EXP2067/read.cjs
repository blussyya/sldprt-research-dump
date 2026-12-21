'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,S,ROOT,NET]=process.argv.slice(2).map(x=>path.resolve(x));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=b=>createHash('sha256').update(b).digest('hex');
const seen=new Set();
for(const q of JSON.parse(fs.readFileSync(0)).rows){
 if(!['916d4a0a','bc3292d7'].includes(q.h.slice(0,8)))continue;
 const roots=q.group==='net'?[NET]:['test files original','test files online','test files new'].map(x=>path.join(ROOT,x));
 let raw;
 if(q.group==='net')raw=fs.readFileSync(path.join(NET,q.h+'.sldprt'));
 else for(const base of roots){
   for(const f of fs.readdirSync(base,{recursive:true}).sort()){
      if(!/\.sldprt$/i.test(f))continue;
      const b=fs.readFileSync(path.join(base,f));
      if(H(b)===q.h){raw=b;break;}
   }
   if(raw)break;
 }
 assert(raw&&H(raw)===q.h&&!seen.has(q.h));seen.add(q.h);
 const A=L.archive(raw);assert.equal(A.code,q.code);
 const o=M.isOLE2(raw)?O.read(raw):null,es=o?o.entries.filter(e=>e.type===2):M.readDirectory(raw);
 const allowed=/^(?:Contents\/)?(?:CnfgObjs|Config-0-ResolvedFeatures|Config-0|CMgrHdr2|CMgr)$/i;
 const data=[], names=new Set();
 for(const e of es.filter(e=>allowed.test(e.name))){
   const key=e.name.replace(/^Contents\//i,'').toLowerCase();
   assert(!names.has(key)); names.add(key);
   const v=o?Buffer.from(o.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(v.length,e.size);
   if(!o)assert.equal(M.crc32(v),e.crc);
   data.push([key,v.toString('base64')]);
 }
 const roles={};
 for(const n of A.names){
    const m=/^(?:Contents\/)?Config-([0-9]+)(?:-(Partition|FeatureBodies\/LocalBodies|ModelHeader|Properties(?:__ZLB|__Zip)?|KeyWords(?:__ZLB|__Zip)?))?$/i.exec(n);
    if(m)(roles[m[1]]??=[]).push(m[2]?.toLowerCase()??'config');
    if(/^(?:Contents\/)?Partition$/i.test(n))(roles[0]??=[]).push('partition');
 }
 console.log(JSON.stringify([q.h,q.group,q.code,q.sel.selected,roles,data]));
}
assert.equal(seen.size,2);
