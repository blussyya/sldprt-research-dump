'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const [reader, ...files] = process.argv.slice(2);
const P = require(path.resolve(reader,'src/parasolid/partition'));
const families = new Set(['Definition','CMgr','Header2','CMgrHdr2','Config-0',
    'Config-0-ModelHeader','Config-0-Properties','Config-0-Properties.xml','ISolidWorksInformation',
    'ISolidWorksInformation.xml','DLUpdateStamp','ModelStamps','SwDocContentMgrInfo']);
const PROPERTIES = Buffer.from('02d5cdd59c2e1b10939708002b2cf9ae','hex');
const DOUBLES = [0.003175,0.001524,0.00635];
const codecs=[['u8',1,(b,i)=>b[i],46],['u16le',2,(b,i)=>b.readUInt16LE(i),46],
    ['u32le',4,(b,i)=>b.readUInt32LE(i),46],['f32le',4,(b,i)=>b.readFloatLE(i),46],
    ['f64le',8,(b,i)=>b.readDoubleLE(i),46],
    ['f32le-fraction',4,(b,i)=>b.readFloatLE(i),Math.fround(.46)],
    ['f64le-fraction',8,(b,i)=>b.readDoubleLE(i),.46]];

function classes(b) {
    const ends=new Map(), bounds=[];
    for (let i=0;i+8<b.length;i++) {
        if (!b.subarray(i,i+4).equals(Buffer.from([255,255,1,0]))) continue;
        const n=b.readUInt16LE(i+4), e=i+6+n;
        if (n<4 || e>b.length) continue;
        const label=b.toString('latin1',i+6,e);
        if (!/^[A-Za-z_][A-Za-z0-9_]+$/.test(label)) continue;
        if (ends.has(label)) ends.set(label,null);
        else ends.set(label,e);
        bounds.push([i,e]);
    }
    return {ends,bounds};
}

function clearText(b) {
    const intervals=[];
    const rx=/(?:[\x20-\x7e]\x00){6,}|[\x20-\x7e]{8,}/g;
    for (const found of b.toString('latin1').matchAll(rx))
        intervals.push([found.index,found.index+found[0].length]);
    return intervals;
}

function checkedData(type,b) {
    const ranges=[];
    if (['Config-0-Properties','ISolidWorksInformation'].includes(type) && b.readUInt16LE(0)===0xfffe) {
        for (let at=8; at+16<=b.length && [2,5].includes(b[at]) && b.subarray(at+1,at+16).equals(PROPERTIES.subarray(1)); at+=20)
            ranges.push([at,at+16,'repeated property descriptor identifier']);
    }
    if (type==='Config-0') {
        for (let at=0; at+24<=b.length; at++)
            if (DOUBLES.every((v,j)=>b.readDoubleLE(at+8*j)===v))
                ranges.push([at,at+24,'three little-endian doubles including 0.001524']);
    }
    return ranges;
}

function testFile(file) {
    const raw=fs.readFileSync(file), streams=P.streams(raw), keys=new Map(), available=new Set();
    function scan(key,b,origin,start,end,ignored) {
        for (const [codec,w,read,want] of codecs)
            for (let i=Math.max(0,start);i+w<=Math.min(end,b.length);i++) {
                if (read(b,i)!==want) continue;
                const found=key+':'+codec+':'+(i-origin);
                const role=ignored.find(([a,z])=>a<i+w&&z>i)?.[2] ?? null;
                keys.set(found,role);
            }
    }
    for (const [name,src] of Object.entries(streams)) {
        const type=name.split('/').at(-1).replace(/^\x05/,'');
        if (!families.has(type)) continue;
        if (available.has(type)) throw Error('duplicate scanned stream family: '+type);
        available.add(type);
        const b=Buffer.from(src);
        const {ends,bounds}=classes(b);
        const roles=bounds.map(x=>[...x,'archive class declaration']).concat(clearText(b).map(x=>[...x,'text']),
            checkedData(type,b));
        scan(type,b,0,0,32768,roles);
        for (const [label,origin] of ends)
            if (origin!==null) scan(type+'@'+label,b,origin,origin-64,origin+128,roles);
    }
    return {sha:createHash('sha256').update(raw).digest('hex'), file, keys, families:[...available].sort()};
}

const rows=files.map(testFile);
function shared(g) {
    const rows=g.map(i=>i.keys);
    const all=[...rows[0]].filter(([k])=>rows.every(r=>r.has(k)));
    const counts={matching:all.length,textOrClass:0,checkedOtherField:0,nonText:0,nonTextU8:0,nonTextWider:0,
        widerFixed:0,widerRelative:0};
    const examples=[],classified={};
    for (const [k] of all) {
        const meanings=rows.map(r=>r.get(k));
        if (meanings.some(Boolean)) {
            if (meanings.some(x=>['archive class declaration','text'].includes(x))) counts.textOrClass++;
            else counts.checkedOtherField++;
            classified[k]=meanings;
        }
        else {
            counts.nonText++;
            if (k.includes(':u8:')) { counts.nonTextU8++; examples.push(k); }
            else {
                counts.nonTextWider++;
                if (k.includes('@')) counts.widerRelative++;
                else counts.widerFixed++;
                examples.push(k);
            }
        }
    }
    return {counts,examples:examples.sort(),classified};
}

console.log(JSON.stringify({
    scannedFiles:rows.map(({sha,families,keys})=>({sha,families,hitCount:keys.size})),
    SW2011:shared(rows.slice(0,4)),SW2022:shared(rows.slice(4,8)),allExceptNet:shared(rows.slice(0,8)),all:shared(rows)
},null,2));
