'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [reader,root,maps,report]=process.argv.slice(2).map(p=>path.resolve(p));
const {streams}=require(reader+'/src/parasolid/partition');
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const sha=b=>createHash('sha256').update(b).digest('hex');
const W=JSON.parse(fs.readFileSync(report)),index=new Map(),result=[];
for(const [h,i,code,q,a,parameter]of W.rows){
 if(!index.has(h))index.set(h,[]);
 index.get(h).push({i,code,q,a,parameter});
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(path.join(root,rel)),h=sha(bytes);
 const data=index.get(h);
 if(!data)continue;
 index.delete(h);
 const named=streams(bytes,codec),m=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz'))));
 for(const {i,code,q,a,parameter}of data){
  const s=m.streams.find(s=>s.id===i),b=named[s.name];
  assert.equal(m.version,code);
  assert.equal(b.length,s.n);
  assert(a<parameter&&parameter<q&&q+306<=b.length);
  result.push([h,i,a,q+306,sha(b.subarray(a,q+306))]);
 }
}
assert.equal(index.size,0);
result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);
const d=sha(JSON.stringify(result));
assert.equal(d,W.spanSHA256);
console.log(JSON.stringify({style:W.style,spans:result.length,spanSHA256:d},null,1));
