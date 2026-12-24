'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,ATLAS]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),H=require(R+'/src/container/history');
const appropriate=/^(?:(?:Contents\/)?(?:CMgr|Header2|CMgrHdr2|Definition)|(?:_MO_VERSION_\d+\/)?History)$/i;
const net=process.argv[5]==='net';
const wanted=new Set(JSON.parse(fs.readFileSync(ATLAS)).rows.map(r=>r[0]));
const seen=new Set();
(async()=>{
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=createHash('sha256').update(raw).digest('hex');
 if((!net&&!wanted.has(h))||seen.has(h))continue;seen.add(h);
 const o=Z.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 if(!all)continue;
 const mgr=all.find(x=>/^(?:Contents\/)?CMgr$/i.test(x.name));
 if(!mgr)continue;
 const extra=new Set(['f1c0c009','f2a1ed2a','4febfc67']);
 const saved=all.filter(x=>appropriate.test(x.name)&&(extra.has(h.slice(0,8))||/(?:^|\/)(?:CMgr|History)$/.test(x.name)));
 const named=new Map(saved.map(x=>[x.name,x]));
 function read(e){
  assert(e&&appropriate.test(e.name));
  if(o)return Buffer.from(o.stream(e));
  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
 }
 const b=read(mgr);
 const v=H.saved(all.map(x=>x.name),n=>read(named.get(n))),code=v.version??v.history.at(-1)?.version;
 if(!code)continue;
 const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);
 if(!process.stdout.write(JSON.stringify([h,code,rows,v.history.map(x=>[x.version,x.time,x.created,x.date?x.date.year*1000+x.date.day:null])])+'\n'))await new Promise(r=>process.stdout.once('drain',r));
}
})().catch(e=>{console.error(e);process.exitCode=1;});
