'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,ROOT,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const Z=require(R+'/src/container/modern');
const {saved}=require(R+'/src/container/history'),O=require(R+'/src/container/ole');
const sha=b=>createHash('sha256').update(b).digest('hex');
const wanted=new Map(JSON.parse(fs.readFileSync(proof)).rows.map(r=>[r.h,r]));
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part')) continue;
 const raw=fs.readFileSync(path.join(ROOT,f)),h=sha(raw),ref=wanted.get(h);
 if(!ref)continue;
 wanted.delete(h);
 const o=Z.isOLE2(raw)?O.read(raw):null;
 const all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 function entry(re){const hits=all.filter(e=>re.test(e.name));assert(hits.length<=1);return hits[0];}
 const allowed=/^(?:Contents\/)?(?:CMgr|CMgrHdr2|Config-0)$|^(?:_MO_VERSION_\d+\/)?History$/i;
 const read=e=>{
  assert(e&&allowed.test(e.name));
  if(o)return Buffer.from(o.stream(e));
  const b=inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
 };
 const v=saved(all.map(x=>x.name),n=>read(all.find(e=>e.name===n)));
 const code=v.version??v.history.at(-1)?.version;
 assert.equal(code,ref.code);
 const rows=[/^((?:Contents\/)?CMgr)$/i,/^((?:Contents\/)?CMgrHdr2)$/i,/^((?:Contents\/)?Config-0)$/i].map(re=>{
  const e=entry(re);return e?[all.indexOf(e),read(e).toString('base64')]:[null,null];
 });
 const configs=all.filter(e=>/^(?:Contents\/)?Config-\d+$/i.test(e.name));
 const ids=configs.map(e=>Number(/(\d+)$/.exec(e.name)[1])).sort((a,b)=>a-b);
 assert.equal(new Set(ids).size,ids.length);
 console.log(JSON.stringify([h,code,ids,rows]));
}
assert.equal(wanted.size,0);
