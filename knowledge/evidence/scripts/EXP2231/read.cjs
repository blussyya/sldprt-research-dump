'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [R,S,ORI,NET,PIN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern'),P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const rows=JSON.parse(fs.readFileSync(PIN)).rows.filter(q=>q.primaryFaces>0&&q.sel.selected!==null&&!q.primaryUnreadable);
const kept=rows.filter(q=>q.code===18000&&q.group==='original');
assert.equal(kept.length,16);
kept.push(...rows.filter(q=>q.code===17000&&q.group==='net').sort((a,b)=>a.h.localeCompare(b.h)).slice(0,4));
assert.equal(kept.length,20);
const W=new Map(kept.map(q=>[q.h,q])),out=[],sha=b=>createHash('sha256').update(b).digest('hex');
const add=(d,k)=>{d[k]=(d[k]??0)+1;},nullword='c2bc928f996e0000';
for(const [group,root]of [['original',ORI],['net',NET]])for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=sha(raw),q=W.get(h);if(!q||q.group!==group)continue;
 W.delete(h);const cfg=q.sel.selected;
 const o=Z.isOLE2(raw)?O.read(raw):null,d=o?o.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const pre=/^(?:Contents\/)?(?:Config-(\d+)-)?Partition$/i;
 const parts=d.filter(e=>{const a=pre.exec(e.name);return a&&Number(a[1]??0)===cfg;});assert.equal(parts.length,1);
 const e=parts[0],b=o?Buffer.from(o.stream(e)):z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize));
 assert.equal(b.length,e.size);if(!o)assert.equal(Z.crc32(b),e.crc);
 const s=P.sections(b,0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
 assert(!s.error&&s.out[0]?.kind==='partition');
 const bytes=Buffer.from(s.out[0].body),g=X.parse(bytes,true);
 assert(!g.error&&g.terminated&&g.consumed===g.total);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S0=new Map(g.spans.map(x=>[x.node+':'+x.label,x]));
 const spans=n=>g.spans.filter(x=>x.node===n.index);
 const suffix=(n,k)=>S0.get(n.index+':'+n.name+'.'+k);
 const read16=(p)=>g.header.littleEndian?bytes.readInt16LE(p):bytes.readInt16BE(p);
 function ptr(n,k){
  if(!n)return null;
  const f=suffix(n,k);if(!f||f.kind!=='p'||Array.isArray(n.values[k]))return null;
  assert(f.start>=n.start&&f.end<=n.end);
  const a=read16(f.start);
  if(a>0){assert.equal(f.end-f.start,2);assert.equal(a-1,n.values[k]);return a-1;}
  const v=read16(f.start+2);assert(a<0&&v>0&&f.end-f.start===4);
  const p=v*32767-a-1;assert.equal(p,n.values[k]);return p;
 }
 function own(n){
  if(n.type!==14){const p=N.get(ptr(n,'owner'));return p?.type===12?p:null;}
  const candidates=new Set();
  for(const k of ['shell','front_shell']){
   const S1=N.get(ptr(n,k));if(S1?.type!==13)continue;
   const a=N.get(ptr(S1,'body')),rg=N.get(ptr(S1,'region')),
         b=rg?.type===19?N.get(ptr(rg,'body')):null;
   if(a?.type===12)candidates.add(a.index);
   if(b?.type===12)candidates.add(b.index);
  }
  return candidates.size===1?N.get([...candidates][0]):null;
 }
 function slot(n,k){
  const f=suffix(n,k);
  if(!f){assert(!Object.hasOwn(n.values,k));return ['absent',null];}
  assert(f.kind==='f'&&f.end-f.start===8&&f.start>=n.start&&f.end<=n.end);
  const word=Buffer.from(bytes.subarray(f.start,f.end));if(g.header.littleEndian)word.reverse();
  const value=word.readDoubleBE(0);
  if(word.toString('hex')===nullword){assert.equal(n.values[k],null);return ['sentinel',null];}
  assert(Object.is(value,n.values[k]));
  return [!Number.isFinite(value)?'nonfinite':value>0?'positive':value<0?'negative':Object.is(value,-0)?'negativeZero':'zero',value];
 }
 const count={},relative={},faceCount=g.nodes.filter(n=>n.type===14).length;
 for(const [kind,id,k]of [['BODY',12,'res_linear'],['EDGE',16,'tolerance'],['FACE',14,'tolerance'],['VERTEX',18,'tolerance']]){
  const T=count[kind]={},C=relative[kind]={};
  for(const n of g.nodes.filter(x=>x.type===id)){
   const [s,v]=slot(n,k);add(T,s);if(s!=='positive'||id===12)continue;
   const other=own(n);if(!other){add(C,'unresolvedOwner');continue;}
   const [state,res]=slot(other,'res_linear');
   add(C,state!=='positive'?'ownerResolution:'+state:v===res?'equal':v<res?'below':'above');
  }
 }
 out.push({h,group,code:q.code,cfg,stream:d.indexOf(e),expandedDigest:sha(bytes),primaryFaceCount:q.primaryFaces,rawFaceCount:faceCount,count,positiveRelativeToOwnedBody:relative});
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h))));
