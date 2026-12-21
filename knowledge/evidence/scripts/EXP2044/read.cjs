'use strict';
const fs=require('node:fs'),path=require('node:path'),a=require('node:assert/strict'),z=require('node:zlib'),sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [rd,sc,root,scope]=process.argv.slice(2).map(p=>path.resolve(p));
const O=require(rd+'/src/container/ole'),P=require(rd+'/src/parasolid/partition'),X=require(rd+'/src/parasolid/xt'),D=require(rd+'/src/container/blast');
const seen=new Set(), want=new Set(JSON.parse(fs.readFileSync(scope)).rows.map(r=>r[0]));
const C={inflate:b=>{const r=z.inflateSync(b,{info:true,maxOutputLength:128<<20});a.equal(r.engine.bytesWritten,b.length);return r.buffer;},inflateRaw:z.inflateRawSync};
const b64=b=>b.toString('base64');
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=sha(raw);
 if(!want.has(h)||seen.has(h))continue;seen.add(h);
 const A=O.read(raw),names=A.entries.filter(x=>x.type===2),read=n=>{const x=names.find(e=>e.name===n);return x?Buffer.from(A.stream(x)):null};
 const old=h.startsWith('77b81e1c'),i=old?0:6,cfg='Config-'+i, b=read(cfg);
 const w=read(old?'CMgrHdr':'CMgrHdr2'), mgr=read('CMgr'), k=read('KeyWords__ZLB'), head=read(old?'Header':'Header2');
 a(b&&w&&mgr&&head);
 let key=null;
 if(k){
  a.equal(k.subarray(0,16).toString('hex'),'231dd571da8148a2a85898b21b89ef99');
  const start=24, end=start+k.readUInt32LE(20);
  a.equal(end+8,k.length);a(k.subarray(end).every(x=>x===0));
  key=C.inflate(k.subarray(start,end));a.equal(key.length,k.readUInt32LE(16));
 }
 const n=cfg+(old?'-Body':'-Partition'), nb=read(n),t=old?D.blast(nb.subarray(4),{maxOutput:128<<20}):null;
 if(old){a.equal(nb.readUInt32LE(0),nb.length-4);a.equal(t.consumed,nb.length-4);}
 const ss=old?null:P.sections(nb,0,C);if(ss)a(!ss.error&&ss.out[0].kind==='partition');
 const native=Buffer.from(old?t.data:ss.out[0].body), p=X.parse(native,true);
 a(p.terminated&&!p.error&&p.consumed===p.total);
 const keep=new Set([12,13,14,15,16,17,24,27,28,29,32,36,79,83]);
 const registry=p.nodes.filter(n=>keep.has(n.type)||/ATTRIB|CIRCLE|CONE|CYLINDER|PLANE|REAL_VALUES|INT_VALUES|SHELL|REGION|WORLD/.test(n.name));
 const meta={number:i,partName:n,stream:b64(b),header:b64(head),manager:b64(w),cmgr:b64(mgr),kw:key?b64(key):null,
 s:[sha(b),sha(head),sha(w),sha(mgr),key&&sha(key),sha(nb),sha(native)], 
 native:registry.map(o=>[o.index,o.name,o.values]), ordinary: names.filter(e=>new RegExp('^'+cfg+'(?:-Body|-Partition)?$','i').test(e.name)).map(e=>[names.indexOf(e),e.name,e.size]), directories:names.filter(e=>/^Config-\d+(?:-CnfgObjs|-Properties)?$/.test(e.name)).reduce((a,e)=>(a[e.name.replace(/-\d+/,'-N')]=(a[e.name.replace(/-\d+/,'-N')]||0)+1,a),{})};
 console.log(JSON.stringify([h,meta]));
}
a.equal(seen.size,want.size);
