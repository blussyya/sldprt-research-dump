'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,F]=process.argv.slice(2).map(x=>p.resolve(x));
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern'),X=require(R+'/src/parasolid/xt'),P=require(R+'/src/parasolid/partition');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const sha=b=>createHash('sha256').update(b).digest('hex'),G=Buffer.from(P.GUID),out=[];
const scope=new Map(),T='/EXP174/';
const rows=JSON.parse(fs.readFileSync(S+T+'bodies.json')), names=JSON.parse(fs.readFileSync(S+T+'names.json'));
const ids=new Map(names.map(x=>[[x[0],x[1],x[2]].join(':'),x]));
for(const f of JSON.parse(fs.readFileSync(F)).frames){
 const k=f.h,a=scope.get(k)??[];a.push(f);scope.set(k,a);
}
assert.equal(rows.length,289);
function kw(b){
 assert(b.subarray(0,16).equals(G));
 let p=16,o=[];
 for(;;){
  const n=b.readUInt32LE(p),c=b.readUInt32LE(p+4);p+=8;
  if(!n&&!c){assert.equal(p,b.length);return Buffer.concat(o);}
  assert(n>0&&c>0&&n<=16<<20&&p+c<=b.length);
  const d=z.inflateSync(b.subarray(p,p+c),{maxOutputLength:n,info:true});
  assert.equal(d.engine.bytesWritten,c);assert.equal(d.buffer.length,n);o.push(d.buffer);p+=c;
 }
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw),frames=scope.get(h);
 if(!frames)continue;scope.delete(h);
 const A=L.archive(raw);
 const o=M.isOLE2(raw)?O.read(raw):null,all=o?o.entries.filter(x=>x.type===2):M.readDirectory(raw);
 const defs=/^(?:Contents\/)?Config-\d+-ResolvedFeatures$/i,ks=/^(?:swXmlContents\/|Contents\/)?KeyWords(?:__ZLB)?$/i;
 const direct=new Map();
 function read(e,allow){
  assert(e&&allow.test(e.name));
  if(direct.has(e))return direct.get(e);
  let b;
  if(o)b=Buffer.from(o.stream(e));
  else {const a=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size,info:true});
        assert(a.engine.bytesWritten===e.compSize&&a.buffer.length===e.size&&M.crc32(a.buffer)===e.crc);b=a.buffer;}
  direct.set(e,b);return b;
 }
 const fx=all.filter(e=>ks.test(e.name));let keyword=null;
 if(fx.length===1){
  const b=read(fx[0],ks);keyword=(fx[0].name.endsWith('__ZLB')?kw(b):b).toString('base64');
 }
 const lb=new Map();
 for(const name of A.names.filter(n=>/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(n))){
   const b=A.read(name),d=sha(b),prev=lb.get(d)??[];
   prev.push([Number(name.match(/Config-(\d+)/i)[1]),b]);lb.set(d,prev);
 }
 const feature=new Map(),framesOut=[];
 for(const f of frames){
   const [a,e]=f.offsets,[found]=rows.filter(x=>x[0]===h.slice(0,8)&&x[1]===f.stream&&x[4]===a);
   assert(found);
   const [,i,entry,ordinal,,flag,native,,,_,member,fc]=found;
   const owner=ids.get([h.slice(0,8),i,entry].join(':'));assert(owner);
   const rr=all[owner[3]],cfg=Number(rr.name.match(/Config-(\d+)/i)[1]);
   if(!feature.has(owner[3]))feature.set(owner[3],[cfg,read(rr,defs).toString('base64')]);
   const picks=lb.get(f.streamDigest)??[];
   assert(picks.length>=1);
   const scoped=picks.filter(x=>x[0]===f.config);
   assert(scoped.length===1);
   const B=scoped[0][1];
   assert(B.readUInt32LE(a-10)===flag&&e===a+4+B.readUInt32LE(a));
   const q=P.sections(B.subarray(0,e),a);assert(!q.error&&q.out.length===1);
   const b=Buffer.from(q.out[0].body);assert(sha(b)===f.expandedDigest);
   const g=X.parse(b,true);assert(!g.error&&g.terminated&&g.consumed===g.total);
   const N=new Map(g.nodes.map(n=>[n.index,n])),D=N.get(native);assert(D.type===12);
   const A2=[];
   for(const n of g.nodes){
      if(n.type!==81||n.values.owner!==native)continue;
      const t=N.get(N.get(n.values.definition)?.values.identifier),name=t?.values.string;
      if(!['BODY_IN_LIGHTWEIGHT_PERM','ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
      const fields=n.values.fields.map(i=>N.get(i)).filter(x=>x?.type===82);
      assert(fields.length===1&&fields[0].length===1);
      const z=g.spans.find(x=>x.node===fields[0].index&&x.label==='INT_VALUES.values');
      const v=(g.header.littleEndian?b.readInt32LE(z.start):b.readInt32BE(z.start));
      assert(z.end-z.start===4&&v===fields[0].values.values[0]);
      A2.push([name,v,z.start]);
   }
   const M2=A2.filter(x=>x[0]==='BODY_IN_LIGHTWEIGHT_PERM');assert(M2.length===(member===null?0:1));
   if(M2.length)assert.equal(M2[0][1],member);
   const nativeFlags={};
   for(const k of ['state','nom_geom_state','body_type']){
     const s=g.spans.find(x=>x.node===D.index&&x.label==='BODY.'+k);
     if(s){assert(s.kind==='u'&&s.end-s.start===1&&b[s.start]===D.values[k]);nativeFlags[k]=[s.start,b[s.start]];}
   }
   framesOut.push({stream:i,frame:f.frame,config:f.config,code:f.code,at:a,ordinal,member,faces:fc,
      outerFlag:flag,outerAt:a-10,expandedDigest:f.expandedDigest,localDigest:f.streamDigest,nativeFlags,
      attr:A2,feature:owner.slice(3,8),rfCfg:cfg});
 }
 out.push({h,keyword,rf:[...feature],frames:framesOut});
}
assert.equal(scope.size,0);
assert.equal(out.reduce((s,x)=>s+x.frames.length,0),289);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
