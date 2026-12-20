'use strict';
const fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,NET,EX]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const {inflateRawSync}=require('node:zlib');
const assert=require('node:assert/strict');
const omit=new Set(JSON.parse(fs.readFileSync(EX))),seen=new Set(),rows=[];
const J=Buffer.from('fffeff0743004f0062006a006500630074002100','hex');
let files=0,streams=0,hits=0,starts=0;
for(const f of fs.readdirSync(NET,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f))continue;
    const raw=fs.readFileSync(path.join(NET,f)),h=createHash('sha256').update(raw).digest('hex');
    if(omit.has(h)||seen.has(h))continue;
    seen.add(h);files++;
    const o=Z.isOLE2(raw)?O.read(raw):null;
    const all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
    if(!all)continue;
    for(const e of all.filter(e=>/^(Contents\/)?CnfgObjs$/.test(e.name))){
        const b=o?Buffer.from(o.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
        if(!o){assert.equal(b.length,e.size); assert.equal(Z.crc32(b),e.crc);}
        streams++;
        for(let i=b.indexOf(J);i>=0;i=b.indexOf(J,i+1)){
            hits++;
            const at=i+J.length;
            if(at+14<=b.length&&b.readUInt32LE(at+2)===2&&b.subarray(at+6,at+12).equals(Buffer.alloc(6))&&[8,128].includes(b.readUInt16LE(at+12))){
                starts++;rows.push([h,i,at]);
            }
        }
    }
}
console.log(JSON.stringify({files,streams,hits,starts,rows}));

