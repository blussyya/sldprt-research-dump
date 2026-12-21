'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,SCOPE]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const hash=b=>createHash('sha256').update(b).digest('hex');
const W=new Map();
for(const row of JSON.parse(fs.readFileSync(SCOPE)).rows){const a=W.get(row[0])??[];a.push(row);W.set(row[0],a);}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=hash(raw),rows=W.get(h);
 if(!rows)continue;W.delete(h);
 const o=Z.isOLE2(raw)?O.read(raw):null,dir=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 const safe=/^(?:Contents\/)?Config-\d+-(?:ResolvedFeatures|LWDATA)$/i;
 function read(e){assert(e&&safe.test(e.name));if(o)return Buffer.from(o.stream(e));const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});assert(b.length===e.size&&Z.crc32(b)===e.crc);return b;}
 for(const i of new Set(rows.map(x=>x[1]))){
  const e=dir[i], n=e?.name.replace(/-ResolvedFeatures$/i,'-LWDATA'), b=read(e), k=dir.filter(x=>x.name===n);
  console.log(JSON.stringify([h,i,k.length===1?read(k[0]).toString('base64'):null,b.toString('base64')]));
 }
}
assert(!W.size);
