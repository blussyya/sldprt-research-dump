'use strict';
const fs=require('node:fs'), path=require('node:path'), z=require('node:zlib');
const assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const [R,S,ROOT,LAYOUT]=process.argv.slice(2).map(x=>path.resolve(x));
const {Reader}=require(S+'/EXP079/archive');
require(S+'/EXP079/classes');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const Z=require(R+'/src/container/modern');
const [want]=JSON.parse(fs.readFileSync(LAYOUT)).rows;
const h=b=>createHash('sha256').update(b).digest('hex');
let result;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(ROOT,f));if(h(raw)!==want.file)continue;
    const A=L.archive(raw),e=A.by.get('Contents/Config-0-ResolvedFeatures');
    const b=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize));
    assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);
    const pre={};
    for(const [c,role]of [['moCommentsFolder_c','@node'],['moCompFeature_c','@comp']]){
        const at=b.indexOf(c)+c.length;
        const v=b.readUInt16LE(at);
        if(v&0x8000)pre[v&0x7fff]=role;
    }
    const r=new Reader(b,b.readUInt32LE(0),pre);r.p=4;r.saveCode=want.code;r.legacy=false;
    const count=r.count();
    try{for(let j=0;j<count;j++)r.object('top');}
    catch(err){result={stop:r.p,next:r.next,error:err.message,slots:want.edges.map(([,k])=>[k,r.objects.has(k)])};}
    break;
}
assert(result);
console.log(JSON.stringify(result));
