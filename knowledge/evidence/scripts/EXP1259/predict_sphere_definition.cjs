'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,scripts,...files]=process.argv.slice(2);
const OLE=require(path.resolve(reader,'src/container/ole'));
const MODERN=require(path.resolve(reader,'src/container/modern'));
const {loadReader}=require(path.resolve(scripts,'native_sphere_core.cjs'));
const api=loadReader(reader);
const hash=b=>createHash('sha256').update(b).digest('hex');

function readDefinition(raw){
    const ole=MODERN.isOLE2(raw)?OLE.read(raw):null;
    const directory=ole?ole.entries:MODERN.readDirectory(raw);
    assert(directory);
    const list=directory.filter(e=>/^(?:Contents\/)?Definition$/.test(e.name));
    assert.equal(list.length,1);
    const [e]=list;
    const buf=ole?Buffer.from(ole.stream(e)):
        Z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
    if(!ole){assert.equal(buf.length,e.size);assert.equal(MODERN.crc32(buf),e.crc);}
    assert(buf.length>=12);
    return {stream:e.name,words:[0,4,8].map(i=>buf.readUInt32LE(i))};
}

for(const file of files){
    const raw=fs.readFileSync(file),sha=hash(raw);
    let model,definition;
    try {model=api.sphere(raw);} catch {
        console.log(JSON.stringify({sha,status:'not one untrimmed sphere from a single native Partition'}));
        continue;
    }
    try {definition=readDefinition(raw);} catch {
        console.log(JSON.stringify({sha,status:'whole sphere but Definition absent or unreadable'}));
        continue;
    }
    const {S,schema,partition}=model;
    const diagonalMetres=Math.sqrt(12)*S.r;
    const denominator=definition.words[0],numerator=.05;
    if(!denominator||denominator>4096){
        console.log(JSON.stringify({sha,status:'whole sphere but Definition prefix outside tested layout',definition}));
        continue;
    }
    const fullToleranceMetres=numerator*diagonalMetres/denominator;
    const splitToleranceMetres=fullToleranceMetres/2;
    function counts(t){
        const step=4*Math.asin(Math.sqrt(t/(2*S.r)));
        return [2*Math.PI,Math.PI].map(a=>Math.ceil(a/step));
    }
    console.log(JSON.stringify({sha,status:'predicted',partition,schema,definition,sphere:{radiusMetres:S.r,
        centreMetres:S.c,axis:S.a,basisX:S.x,sense:S.sense},diagonalMetres,numerator,denominator,
        fullToleranceMetres,splitToleranceMetres,fullCounts:counts(fullToleranceMetres),
        splitCounts:counts(splitToleranceMetres)}));
}
