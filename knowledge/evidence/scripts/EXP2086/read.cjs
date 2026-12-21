'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(p=>path.resolve(p));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=b=>createHash('sha256').update(b).digest('hex');
const targets=new Set();
let refused=0;
const mode=process.argv[5];
const safe=/^(?:Contents\/)?(?:Header2|CMgr|CMgrHdr2|ModelStamps|Config-\d+(?:-ModelHeader)?)$/i;
for(const base of (mode==='original'?['test files original','test files online','test files new'].map(x=>path.join(ROOT,x)):[ROOT]))for(const f of fs.readdirSync(base,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(path.join(base,f)),h=H(b);
 if(targets.has(h))continue; targets.add(h);
 const A=L.archive(b),o=M.isOLE2(b)?O.read(b):null,E=o?o.entries.filter(e=>e.type===2):M.readDirectory(b);
 if(A===null||!E){refused++;continue;}
 const header=E.filter(e=>/^(?:Contents\/)?Header2$/i.test(e.name));
 if(header.length!==1)continue;
 const hds=[];
 for(const e of E.filter(e=>safe.test(e.name))){
   const q=o?Buffer.from(o.stream(e)):z.inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(q.length,e.size);if(!o)assert.equal(M.crc32(q),e.crc);
   hds.push([E.indexOf(e),e.name,H(q),q.toString('base64')]);
 }
 console.log(JSON.stringify([h,A.code,E.filter(e=>safe.test(e.name)).map(e=>[e.name,e.size]),hds]));
}
console.error(mode,targets.size,refused);
