'use strict';
const fs=require('node:fs'),p=require('node:path'),assert=require('node:assert/strict');
const z=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ORI,NET,RO]=process.argv.slice(2).map(s=>p.resolve(s));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sh=b=>createHash('sha256').update(b).digest('hex');
const mask=/^(?:Contents\/)?(?:(Config-(\d+))|Header2)$/i;
const proof=new Map(JSON.parse(fs.readFileSync(RO)).rows.map(r=>[r.h,r]));
for(const [group,root] of [['original',ORI],['net',NET]]) {
  for(const n of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(n)||n.split(p.sep).some(v=>v==='not-a-part'||v==='.git'))continue;
    const raw=fs.readFileSync(p.join(root,n)),h=sh(raw),q=proof.get(h);
    if(!q||group!==q.group)continue;
    proof.delete(h);
    const x=L.archive(raw);assert.equal(x.code,q.code);
    const a=M.isOLE2(raw)?O.read(raw):null,e=a?a.entries.filter(e=>e.type===2):M.readDirectory(raw),out={};
    const names=e.map(t=>t.name);
    const modelHeaders=names.filter(n=>/(?:^|\/)Config-\d+-ModelHeader$/i.test(n)).length;
    for(const i of e){
      const m=i.name.match(mask);if(!m)continue;
      const k=m[1]?m[2]:'document';assert(!(k in out));
      const b=a?Buffer.from(a.stream(i)):z.inflateRawSync(raw.subarray(i.dataStart,i.dataStart+i.compSize),{maxOutputLength:Math.max(1,i.size)});
      if(!a){assert.equal(b.length,i.size);assert.equal(M.crc32(b),i.crc);}
      assert(b.length<=64*1024*1024);
      out[k]=[b.toString('base64'),sh(b)];
    }
    console.log(JSON.stringify({h,group,code:q.code,sel:q.sel,modelHeaders,records:out}));
  }
}
assert.equal(proof.size,0);
