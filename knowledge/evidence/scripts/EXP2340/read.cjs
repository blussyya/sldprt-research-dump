'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,S,ROOT,PROOF,GROUP]=process.argv.slice(2);
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex');
const W=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(x=>x.group===GROUP).map(x=>[x.h,x]));
const allowed=/^(?:Contents\/)?(?:Header2|CMgr|CMgrHdr2|ModelStamps|Config-\d+-ModelHeader)$/i;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part')) continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=W.get(h);if(!q)continue;W.delete(h);
 const A=L.archive(raw);assert.equal(A.code,q.code);
 const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 const rows=[];
 for(const [i,e] of all.entries()){
  if(!allowed.test(e.name))continue;
  let b;
  if(o)b=Buffer.from(o.stream(e));
  else {const out=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{info:true,maxOutputLength:Math.max(1,e.size)});
   assert.equal(out.engine.bytesWritten,e.compSize);b=out.buffer;assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
  assert(b.equals(A.read(e.name)));
  rows.push([i,e.name.replace(/^Contents\//i,''),b.toString('base64')]);
 }
 const configs=all.flatMap(e=>{const m=/^(?:Contents\/)?Config-(\d+)$/i.exec(e.name);return m?[Number(m[1])]:[];}).sort((a,b)=>a-b);
 assert.equal(new Set(configs).size,configs.length);
 console.log(JSON.stringify({h,code:q.code,group:GROUP,configs,rows}));
}
assert.equal(W.size,0);
