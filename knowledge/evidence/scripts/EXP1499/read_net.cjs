'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,NET,EX]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const omit=new Set(JSON.parse(fs.readFileSync(EX))),seen=new Set();
const tag=Buffer.from('ffff01001a00','hex');
const marker=Buffer.concat([tag,Buffer.from('moParameterToleranceData_c')]);
let files=0,streams=0,literal=0;
(async()=>{
for(const f of fs.readdirSync(NET,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(NET,f)),h=createHash('sha256').update(raw).digest('hex');
 if(omit.has(h)||seen.has(h))continue;
 seen.add(h);files++;
 const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 if(!all)continue;
 for(const [i,e]of all.entries()){
  if(!/^(?:Contents\/)?CnfgObjs$/.test(e.name))continue;
  const b=o?Buffer.from(o.stream(e)):inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
  if(!o){assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);}
  streams++;
  if(!b.includes(marker))continue;
  literal++;
  if(!process.stdout.write(JSON.stringify([h,i,b.toString('base64')])+'\n'))
      await new Promise(resolve=>process.stdout.once('drain',resolve));
 }
}
console.log(JSON.stringify([null,{files,streams,literal}]));
})().catch(e=>{console.error(e);process.exitCode=1;});
