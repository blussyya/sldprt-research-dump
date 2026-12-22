'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),Z=require('node:zlib');
const [R,ROOT]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const sha=b=>createHash('sha256').update(b).digest('hex');
const rx=/^(?:Contents\/)?VisualStates__ZLB$/i,H=Buffer.from('231dd571da8148a2a85898b21b89ef99','hex');
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw);
 const o=M.isOLE2(raw)?O.read(raw):null,ds=o?o.entries.filter(x=>x.type===2):M.readDirectory(raw);
 if(!ds)continue;
 for(const [i,e]of ds.entries()){
  if(!rx.test(e.name))continue;
  const b=o?Buffer.from(o.stream(e)):Z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
  assert.equal(b.length,e.size);if(!o)assert.equal(M.crc32(b),e.crc);
  if(!b.subarray(0,16).equals(H))continue;
  let p=16;
  const result=[];
  for(;p+8<=b.length;){
   const n=b.readUInt32LE(p),m=b.readUInt32LE(p+4);p+=8;
   if(n===0&&m===0)break;
   if(!n||n>64*1024*1024||!m||p+m>b.length)break;
   const z=Z.inflateSync(b.subarray(p,p+m),{maxOutputLength:n,info:true});
   assert(z.buffer.length===n&&z.engine.bytesWritten===m);
   result.push(z.buffer.toString('base64'));p+=m;
  }
  if(p!==b.length||!b.subarray(-8).every(x=>x===0))continue;
  console.log(JSON.stringify({h,i,stream:sha(b),blocks:result}));
 }
}
