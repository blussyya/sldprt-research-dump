'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [reader,fixtureRoot,mapRoot,offsetJSON]=process.argv.slice(2).map(p=>path.resolve(p));
const {streams}=require(reader+'/src/parasolid/partition');
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const digest=b=>createHash('sha256').update(b).digest('hex');
const wanted=new Map(),results=[];
for(const [prefix,stream,code,start,end]of JSON.parse(fs.readFileSync(offsetJSON))){
 if(!wanted.has(prefix))wanted.set(prefix,[]);
 wanted.get(prefix).push({stream,code,start,end});
}
for(const name of fs.readdirSync(fixtureRoot,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const bytes=fs.readFileSync(path.join(fixtureRoot,name)),h=digest(bytes),key=h.slice(0,8);
 const offsets=wanted.get(key);
 if(!offsets)continue;
 wanted.delete(key);
 const A=streams(bytes,codec);
 const saved=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(mapRoot,h+'.json.gz'))));
 for(const {stream,code,start,end}of offsets){
  assert.equal(code,saved.version);
  const m=saved.streams.find(x=>x.id===stream);
  const b=A[m.name];
  assert.equal(b.length,m.n);
  assert(end<=b.length);
  results.push([h,stream,start,digest(b.subarray(start,end))]);
 }
}
assert.equal(wanted.size,0);
results.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]);
console.log(JSON.stringify({spans:results.length,spanSHA256:digest(JSON.stringify(results))},null,1));
