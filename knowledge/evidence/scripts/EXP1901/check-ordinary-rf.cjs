'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,ROOT,INPUT]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const hash=b=>createHash('sha256').update(b).digest('hex');
const targets=new Map(), scanned=[];
for(const [h,i,c,a,b,d] of JSON.parse(fs.readFileSync(INPUT)).scopes){
    const inner=targets.get(h)??new Map();
    if(inner.has(i))assert.equal(inner.get(i),d);
    inner.set(i,d);targets.set(h,inner);
}
for(const file of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(file)||file.split(path.sep).some(s=>s==='not-a-part'||s==='.git'))continue;
    const raw=fs.readFileSync(path.join(ROOT,file)),h=hash(raw);
    if(!targets.has(h))continue;
    const o=Z.isOLE2(raw)?O.read(raw):null;
    const entries=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    for(const [i,d] of targets.get(h)){
       const row=entries[i];assert(/^(?:Contents\/)?Config-\d+-ResolvedFeatures$/i.test(row?.name),JSON.stringify([h,i,row?.name]));
       let payload;
       if(o)payload=Buffer.from(o.stream(row));
       else{
           payload=z.inflateRawSync(raw.subarray(row.dataStart,row.dataStart+row.compSize),{maxOutputLength:Math.max(row.size,1)});
           assert(payload.length===row.size&&Z.crc32(payload)===row.crc);
       }
       const seen=hash(payload); assert.equal(seen,d);
       scanned.push([h,i,payload.length,seen]);
    }
    targets.delete(h);
}
assert.equal(targets.size,0);
console.log(JSON.stringify(scanned.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1])));
