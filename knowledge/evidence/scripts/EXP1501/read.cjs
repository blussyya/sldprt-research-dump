'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const expected=new Set(JSON.parse(fs.readFileSync(0,'utf8')));
const out=[];
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');
 if(!expected.delete(h))continue;
 const o=Z.isOLE2(raw)?O.read(raw):null;
 const all=(o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw)).filter(e=>/^(?:Contents\/)?CMgr$/.test(e.name));
 assert.equal(all.length,1);
 const e=all[0],b=o?Buffer.from(o.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
 if(!o){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
 process.stdout.write(JSON.stringify([h,b.toString('base64')])+'\n');
}
assert.equal(expected.size,0);
