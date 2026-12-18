'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [reader,source,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},Q=new Map(),groups=new Map(),result=[],stats={};
const sourceRows=JSON.parse(source.endsWith('.xz')?execFileSync('xz',['-dc',source]):fs.readFileSync(source));
const bump=(k,n=1)=>stats[k]=(stats[k]??0)+n,ints=Array.from({length:105},(_,i)=>i+1);
const allowed=new Set(['Header2','Definition','CMgr','CMgrHdr2','ISolidWorksInformation','ModelStamps',
 'Config-N','Config-N-ModelHeader','Config-N-LWDATA','Config-N-Properties','SwDocContentMgrInfo','DocumentSummaryInformation']);
for(const r of sourceRows.rows)if(r.bodies.length===1&&r.bodies[0].lo<r.bodies[0].hi)Q.set(r.file,[r.code,r.bodies[0]]);
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,f)),id=createHash('sha256').update(raw).digest('hex');
 if(!Q.has(id))continue;
 const [code,b]=Q.get(id);Q.delete(id);
 const all=P.streams(raw,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const primary=P.extractPrimary(raw,native,codec),cfg=primary.name?.match(/Config-\d+/)?.[0],m=build(P.assemble(native,primary.name,codec,{}).parsed);
 if(new Set(m.faces.map(f=>f.body)).size!==1){bump('excludedMultiBody');continue;}
 const files=new Map(),d=b.box.diagonal;
 for(const [k,v] of Object.entries(all)){
  const x=k.split('/').at(-1),y=x.replace(/^Config-\d+/,'Config-N');
  if(!allowed.has(y)||x.startsWith('Config-')&&(!cfg||!(x===cfg||x.startsWith(cfg+'-'))))continue;
  if(files.has(y))throw Error('duplicate metadata family');
  files.set(y,Buffer.from(v));
 }
 const M={
  older: q=>.025*d/q,
  newer: q=>.05*d/(6+1.6*q),
  halfFactor: q=>.025*d/(6+1.6*q)
 };
 bump('includedSingleBody');
 for(const [k,s]of Object.entries(M)){
  const hits=ints.filter(i=>b.lo<=s(i)&&s(i)<b.hi);
  if(hits.length)bump(k+'HasCandidate');
  if(!hits.length)continue;
  const key=code+':'+k;
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push({id,set:new Set(hits),files});
 }
 const key=code+':direct';
 if(!groups.has(key))groups.set(key,[]);
 groups.get(key).push({id,lo:b.lo,hi:b.hi,files});
}
if(Q.size)throw Error('missing fixtures');
function literals(b){
 const R=new Map(),text=b.toString('latin1');
 const re=/\xff\xff([\x00-\x04])\x00([\x04-\x50])\x00((?:mo|sw)[A-Za-z0-9_]+)/g;
 for(const m of text.matchAll(re)){
  const n=m[2].charCodeAt(0),name=m[3].slice(0,n);
  if(name.length!==n||!name.endsWith('_c'))continue;
  const key=m[1].charCodeAt(0)+':'+name;
  if(!R.has(key))R.set(key,[]);
  R.get(key).push(m.index+6+n);
 }
 return R;
}
const integer=[['u8',1,(b,i)=>b[i]],['u16',2,(b,i)=>b.readUInt16LE(i)],['u32',4,(b,i)=>b.readUInt32LE(i)]];
const floating=[['f32',4,(b,i)=>b.readFloatLE(i)],['f64',8,(b,i)=>b.readDoubleLE(i)]];
const fractions=floating.map(([s,w,f])=>[s+'Fraction',w,(b,i)=>100*f(b,i)]);
const scaled=floating.flatMap(([s,w,f])=>[['metres',1],['millimetres',1e-3],['inches',.0254]].map(([k,v])=>[s+':'+k,w,(b,i)=>v*f(b,i)]));
for(const [key,A]of groups){
 const direct=key.endsWith(':direct');
 if(A.length<3)continue;
 if(direct?Math.max(...A.map(x=>x.lo))<Math.min(...A.map(x=>x.hi)):ints.some(q=>A.every(v=>v.set.has(q))))continue;
 bump('informativeGroups');
 for(const family of allowed){
  if(!A.every(q=>q.files.has(family)))continue;
  const B=A.map(x=>x.files.get(family)),N=Math.min(...B.map(x=>x.length),32768);
  const enc=direct?scaled:[...integer,...floating,...fractions];
  const E=B.map(literals),anchors=[...E[0]].filter(([k,v])=>v.length===1&&E.every(x=>x.get(k)?.length===1)).map(([k])=>k).sort();
  const match=[],relative=[];
  let fixedTested=0,relativeTested=0;
  const fits=(x,i)=>direct?A[i].lo<=x&&x<A[i].hi:Math.abs(x-Math.round(x))<1e-6&&A[i].set.has(Math.round(x));
  for(const [kind,w,read]of enc)for(let off=0;off+w<=N;off++){
   fixedTested++;
   if(B.every((b,i)=>fits(read(b,off),i)))match.push([kind,off,B.map(b=>read(b,off))]);
  }
  for(const anchor of anchors)for(const [kind,w,read]of enc)for(let shift=-64;shift<=128;shift++){
   const at=E.map(x=>x.get(anchor)[0]+shift);
   if(!at.every((a,i)=>a>=0&&a+w<=B[i].length))continue;
   relativeTested++;
   if(B.every((b,i)=>fits(read(b,at[i]),i)))relative.push([anchor,kind,shift,B.map((b,i)=>read(b,at[i]))]);
  }
  result.push({key,family,parts:A.length,anchors:anchors.length,fixedTested,relativeTested,match,relative});
 }
}
console.log(JSON.stringify({stats,result},null,2));
