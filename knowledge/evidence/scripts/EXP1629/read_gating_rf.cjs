'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,PROOF,mode]=process.argv.slice(2);
const Z=require(path.resolve(R,'src/container/modern')),O=require(path.resolve(R,'src/container/ole'));
const wanted=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.group===mode).map(r=>[r.h,r]));
const allow=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex'),q=wanted.get(h);
 if(!q)continue;wanted.delete(h);
 const ole=Z.isOLE2(raw)?O.read(raw):null, all=ole?ole.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 for(const [i,e] of all.entries()){
  const m=allow.exec(e.name);if(!m)continue;
  const cfg=Number(m[1]);
  if(cfg!==q.sel?.selected&&!q.sel?.ids.includes(cfg))continue;
  let b;
  if(ole)b=Buffer.from(ole.stream(e));
  else{
   b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
  }
  console.log(JSON.stringify([h,q.code,cfg,i,b.toString('base64')]));
 }
}
assert.equal(wanted.size,0);
