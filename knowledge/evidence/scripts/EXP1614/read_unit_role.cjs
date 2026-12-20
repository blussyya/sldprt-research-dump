'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync,inflateSync}=require('node:zlib');
const [R,ROOT,PROOF,MODE]=process.argv.slice(2);
const Z=require(path.resolve(R,'src/container/modern')),O=require(path.resolve(R,'src/container/ole'));
const wanted=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.group===MODE).map(r=>[r.h,r]));
const config=/^(?:Contents\/)?Config-(\d+)$/i;
const document=/^(?:docProps\/)?ISolidWorksInformation(?:\.xml)?$/i;
const marker=Buffer.from([255,255,1,0,14,0,...Buffer.from('moUnitsTable_c')]);
const seen=new Set();
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');
 const row=wanted.get(h);
 if(!row||seen.has(h))continue;seen.add(h);
 const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const cfg=row.sel?.selected;
 function read(e){
   assert(config.test(e.name)||document.test(e.name));
   if(o)return Buffer.from(o.stream(e));
   const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
 }
 const a=all.find(e=>document.test(e.name));
 const d=a?read(a).toString('utf8'):null;
 const scopes=[];
 for(const e of all){
   const m=config.exec(e.name);
   if(!m)continue;
   const b=read(e), p=b.indexOf(marker);
   if(p<0||b.indexOf(marker,p+1)>=0)continue;
   scopes.push([+m[1],all.indexOf(e),p,b.subarray(p,Math.min(p+4600,b.length)).toString('base64')]);
 }
 console.log(JSON.stringify({h,code:row.code,cfg,active:row.sel?.active??[],scopes,d}));
}
assert.equal(seen.size,wanted.size);
