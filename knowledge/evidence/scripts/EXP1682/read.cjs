'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),Z=require('node:zlib');
const [R,ROOT,SCOPE]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const sha=b=>createHash('sha256').update(b).digest('hex');
const wanted=new Map(JSON.parse(fs.readFileSync(SCOPE)).map(q=>[q.h,q]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),q=wanted.get(h);
    if(!q)continue;
    wanted.delete(h);
    const ole=M.isOLE2(raw)?O.read(raw):null;
    const directory=ole?ole.entries.filter(x=>x.type===2):M.readDirectory(raw);
    const entry=directory[q.i];
    assert(/^(?:Contents\/)?VisualStates__ZLB$/i.test(entry.name));
    const b=ole?Buffer.from(ole.stream(entry)):Z.inflateRawSync(raw.subarray(entry.dataStart,entry.dataStart+entry.compSize),
            {maxOutputLength:entry.size});
    if(!ole)assert.equal(M.crc32(b),entry.crc);
    assert.equal(b.length,entry.size);assert.equal(b.length,q.total);
    assert(b.subarray(0,16).equals(Buffer.from('231dd571da8148a2a85898b21b89ef99','hex')));
    const [a,z,kind,chunks,size]=q.info;
    assert.equal(a,0);assert.equal(z,b.length);assert.equal(kind,'wrapper');assert.equal(chunks.length,1);
    const [p,end,innerStart,n]=chunks[0];
    assert.equal(p,16);assert.equal(innerStart,0);
    assert.equal(n,size);assert.equal(size,q.size);
    assert.equal(b.readUInt32LE(p),n);assert.equal(b.readUInt32LE(p+4),end-p-8);
    assert.equal(b.length,end+8);assert(b.subarray(end).every(x=>x===0));
    const data=b.subarray(p+8,end),inflated=Z.inflateSync(data,{maxOutputLength:q.size,info:true});
    assert.equal(inflated.engine.bytesWritten,data.length);assert.equal(inflated.buffer.length,q.size);
    assert.equal(inflated.buffer.readUInt32LE(0),q.c);
    console.log(JSON.stringify({h,i:q.i,j:q.j,c:q.c,streamHash:sha(b),expandedHash:sha(inflated.buffer),
                comp:[p+8,end],end:[end,b.length],stream:b.toString('base64'),data:inflated.buffer.toString('base64')}));
}
assert.equal(wanted.size,0);
