'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,PROOF]=process.argv.slice(2).map(x=>path.resolve(x));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const sha=b=>createHash('sha256').update(b).digest('hex');
const h=JSON.parse(fs.readFileSync(PROOF)).streams.find(q=>q.c===7000).h;
let complete=false;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f));
 if(sha(raw)!==h)continue;
 const o=M.isOLE2(raw)?O.read(raw):null,ds=o?o.entries.filter(x=>x.type===2):M.readDirectory(raw);
 for(const [i,e]of ds.entries()){
  if(!/^(?:Contents\/)?(?:Header2|Config-\d+-ModelHeader|(?:KeyWords|Features)(?:__ZLB)?)$/i.test(e.name))continue;
  const b=o?Buffer.from(o.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
  assert(b.length===e.size&&(o||M.crc32(b)===e.crc));
  console.log(JSON.stringify({h,i,n:e.name,raw:b.toString('base64')}));
 }
 complete=true;break;
}
assert(complete);
