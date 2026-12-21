'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{inflateRawSync}=require('node:zlib');
const [R,S,ROOT,NET,G]=process.argv.slice(2).map(x=>path.resolve(x));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=b=>createHash('sha256').update(b).digest('hex');
const scope=JSON.parse(fs.readFileSync(G));
for(const [group,bases] of [['original',['test files original','test files online','test files new'].map(x=>path.join(ROOT,x))],['net',[NET]]]){
 const seen=new Set(),want=new Set(scope[group]);
 for(const base of bases)for(const f of fs.readdirSync(base,{recursive:true}).sort()){
   if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
   const b=fs.readFileSync(path.join(base,f)),h=H(b);
   if(seen.has(h)||!want.has(h))continue;
   seen.add(h);
   {
     const A=L.archive(b),o=M.isOLE2(b)?O.read(b):null,E=o?o.entries.filter(e=>e.type===2):M.readDirectory(b);
     const normalized=e=>e.name.replace(/^Contents\//i,'');
     const nd=E.filter(e=>/^CMgr$/i.test(normalized(e))),nh=E.filter(e=>/^CMgrHdr2$/i.test(normalized(e)));
     assert.equal(nd.length,1);assert.equal(nh.length,1);
     const out=[];
     function byte(e){
       const q=o?Buffer.from(o.stream(e)):inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
       assert.equal(q.length,e.size);if(!o)assert.equal(M.crc32(q),e.crc);return q;
     }
     for(const e of E.filter(e=>/^(?:CMgr(?:Hdr2)?|Config-\d+(?:-ResolvedFeatures)?)$/i.test(normalized(e)))){
       if(e!==nd[0]&&e!==nh[0]&&!e.size)continue;
       const q=byte(e);
       if(e!==nd[0]&&e!==nh[0]&&!q.includes(Buffer.from('moExtObject_c')))continue;
       out.push([E.indexOf(e),normalized(e),q.toString('base64')]);
     }
     console.log(JSON.stringify([group,h,A.code,o?'OLE':'Modern',[],out]));
   }
 }
 assert.equal(seen.size,want.size);
}
