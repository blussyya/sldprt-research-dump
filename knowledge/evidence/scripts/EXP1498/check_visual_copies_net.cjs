'use strict';
const fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const [R,S,NET,EX]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const {inflateRawSync}=require('node:zlib');
const assert=require('node:assert/strict');
const omit=new Set(JSON.parse(fs.readFileSync(EX))),seen=new Set(),rows=[];
const A=Buffer.from('ffff01001400','hex'),P=Buffer.concat([A,Buffer.from('moPartConfigObject_c')]),V=Buffer.concat([A,Buffer.from('moVisualProperties_c')]), T=Buffer.from('00000380','hex');
let files=0,streams=0,withLiteral=0,guarded=0,records=0,nonmatch=0;
for(const f of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(NET,f)),h=createHash('sha256').update(raw).digest('hex');
 if(omit.has(h)||seen.has(h))continue;
 seen.add(h);files++;
 const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 if(!all)continue;
 for(const e of all.filter(e=>/^(Contents\/)?CnfgObjs$/.test(e.name))){
  const b=o?Buffer.from(o.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
  if(!o){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
  streams++;
  if(b.indexOf(V)<0)continue;
  withLiteral++;
  if(b.indexOf(P)!==2||b.indexOf(V)!==38||b.readUInt16LE(256)!==0x8001)continue;
  guarded++;
  const v=b.subarray(64,256),offs=[];
  for(let a=b.indexOf(T,256);a>=0;a=b.indexOf(T,a+1)){
   if(a+198>b.length||b.readUInt16LE(a+196)!==0x8001)continue;
   const eq=b.subarray(a+4,a+196).equals(v);
   if(eq){records++;offs.push(a);}else nonmatch++;
  }
  rows.push([h,offs]);
 }
}
console.log(JSON.stringify({files,streams,withLiteral,guarded,records,nonmatch,rows}));

