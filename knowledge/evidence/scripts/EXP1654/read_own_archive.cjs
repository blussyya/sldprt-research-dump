'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,PROOF]=process.argv.slice(2);
const Z=require(path.resolve(R,'src/container/modern'));
const O=require(path.resolve(R,'src/container/ole'));
const only=JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.agrees);
assert.equal(only.length,1);
const [q]=only;
const keep=new RegExp('^(?:Contents/)?Config-'+q.pinned+'(?:-ResolvedFeatures)?$','i');
let found=false;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f));
    if(createHash('sha256').update(raw).digest('hex')!==q.h)continue;
    const ole=Z.isOLE2(raw)?O.read(raw):null, all=ole?ole.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    const rows=[];
    for(const [i,e]of all.entries()){
        if(!keep.test(e.name))continue;
        const b=ole?Buffer.from(ole.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        if(!ole){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
        rows.push([i,e.name.endsWith('-ResolvedFeatures')?'rf':'config',b.toString('base64')]);
    }
    assert.equal(rows.length,2);
    console.log(JSON.stringify({h:q.h,code:q.code,rows}));
    found=true;
    break;
}
assert.ok(found);
