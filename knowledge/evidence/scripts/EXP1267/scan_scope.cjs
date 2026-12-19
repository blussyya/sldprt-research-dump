'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2);
const OLE=require(path.resolve(reader,'src/container/ole'));
const Modern=require(path.resolve(reader,'src/container/modern'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const classes=/^(mo[A-Za-z0-9_]*_c|FaceIdHolderBase|moFR[A-Za-z0-9_]*|su[A-Z][A-Za-z0-9_]*)$/;
function gather(raw){
    const ole=Modern.isOLE2(raw)?OLE.read(raw):null;
    const entries=ole?ole.entries:Modern.readDirectory(raw);
    if(!entries)return [];
    const matches=entries.filter(e=>/(^|\/)MBLinkData$/i.test(e.name));
    return matches.map(e=>{
        if(ole)return Buffer.from(ole.stream(e));
        assert(e.size<64*1024*1024);
        const b=Z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        assert.equal(b.length,e.size);assert.equal(Modern.crc32(b),e.crc);
        return b;
    });
}
function typedMarkers(b){
    const out=[];
    for(let offset=b.indexOf(Buffer.from([255,255]));offset!==-1;offset=b.indexOf(Buffer.from([255,255]),offset+1)){
        if(offset+6>b.length)continue;
        const schema=b.readUInt16LE(offset+2),size=b.readUInt16LE(offset+4),end=offset+6+size;
        if(schema>16||size<4||size>80||end>b.length)continue;
        const literal=b.toString('latin1',offset+6,end);
        if(!classes.test(literal))continue;
        out.push({offset,end,schema,literal});
    }
    return out;
}
const seen=new Set(),totals={inputFiles:0,distinctFiles:0,readerErrors:0,streamFiles:0,empties:0,
    sixByteNonzeroTail:0,emptyAllZero:0,nonemptyStreams:0,nonemptyBytes:0};
const rows=[];
const six={};
for(const root of roots){
    const isDir=fs.statSync(root).isDirectory();
    const files=isDir?fs.readdirSync(root,{recursive:true}).map(f=>path.join(root,f)):[root];
    for(const f of files.sort()){
        if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
        totals.inputFiles++;
        const raw=fs.readFileSync(f),sha=hash(raw);
        if(seen.has(sha))continue;
        seen.add(sha);totals.distinctFiles++;
        let streams;
        try{streams=gather(raw);}catch{totals.readerErrors++;continue;}
        if(streams.length)totals.streamFiles++;
        for(const b of streams){
            if(b.length===6){
                totals.empties++;
                totals.emptyAllZero+=Number(b.every(x=>x===0));
                totals.sixByteNonzeroTail+=Number(b.readUInt16LE(4)!==0);
                const k=[b.readUInt32LE(0),b.readUInt16LE(4)].join(':');
                six[k]=(six[k]??0)+1;
                continue;
            }
            totals.nonemptyStreams++;totals.nonemptyBytes+=b.length;
            const markers=typedMarkers(b);
            rows.push({sha,container:Modern.isOLE2(raw)?'ole':'modern',bytes:b.length,markers,
                startU32:b.length>=4?b.readUInt32LE(0):null,
                startU16At4:b.length>=6?b.readUInt16LE(4):null,
                firstStartAfterSix:markers[0]?.offset===6,
                trailerZeroByteCount:(()=>{let i=b.length;while(i>0&&b[i-1]===0)i--;return b.length-i;})()});
        }
    }
}
console.log(JSON.stringify({totals,sixByteLayouts:six,rows},null,2));
