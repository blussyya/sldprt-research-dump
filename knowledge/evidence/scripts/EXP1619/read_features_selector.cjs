'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync,inflateSync}=require('node:zlib');
const [R,ROOT,PROOF,MODE]=process.argv.slice(2);
const Z=require(path.resolve(R,'src/container/modern')),O=require(path.resolve(R,'src/container/ole'));
const W=new Map(JSON.parse(fs.readFileSync(PROOF)).rows.filter(r=>r.group===MODE).map(r=>[r.h,r]));
const allow=/^(?:swXmlContents\/)?Features(?:__ZLB)?$/i;
const guid=Buffer.from('231dd571da8148a2a85898b21b89ef99','hex');
function decode(b){
    assert.ok(b.subarray(0,16).equals(guid));
    let p=16, out=[], total=0;
    while(p+8<=b.length){
        const n=b.readUInt32LE(p),c=b.readUInt32LE(p+4);
        p+=8;
        if(n===0&&c===0){assert.equal(p,b.length);return Buffer.concat(out);}
        assert.ok(n>0&&c>0&&n<=16*1024*1024-total&&p+c<=b.length);
        const x=inflateSync(b.subarray(p,p+c),{maxOutputLength:n});
        assert.equal(x.length,n);
        out.push(x);p+=c;total+=n;
    }
    assert.fail('missing exact end of bounded Features stream');
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex'),q=W.get(h);
    if(!q)continue;W.delete(h);
    const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    const fts=all.filter(e=>allow.test(e.name));
    if(fts.length!==1){console.log(JSON.stringify({h,code:q.code,status:fts.length?'duplicateFeatures':'noFeatures'}));continue;}
    try{
        const e=fts[0];let b;
        if(o)b=Buffer.from(o.stream(e));
        else{
            assert.ok(e.size<16*1024*1024);
            b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
            assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
        }
        const packed=/__ZLB$/i.test(e.name);
        if(packed)b=decode(b);
        console.log(JSON.stringify({h,code:q.code,status:'ok',packed,xml:b.toString('base64')}));
    }catch{console.log(JSON.stringify({h,code:q.code,status:'featuresFramingRejected'}));}
}
assert.equal(W.size,0);
