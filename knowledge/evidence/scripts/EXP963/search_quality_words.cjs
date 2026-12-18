'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const [root,reader,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{saved}=require(p.join(reader,'src/container/history'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},q=JSON.parse(execFileSync('xz',['-dc',source]));
const sets=Object.fromEntries(Object.entries(q.checks).map(([s,v])=>[s,v.perPart]));
const keys=new Set(['Header2','Definition','CMgr','CMgrHdr2','ISolidWorksInformation','ModelStamps','Config-N','Config-N-ModelHeader','Config-N-LWDATA']);
const groups=new Map(),out=[];
for(const file of fs.readdirSync(root).filter(v=>/\.sldprt$/i.test(v)).sort()){
 const raw=fs.readFileSync(p.join(root,file)),id=createHash('sha256').update(raw).digest('hex');
 if(!Object.values(sets).some(q=>q[id]?.length))continue;
 const all=P.streams(raw,codec),ns=Object.keys(all),vv=saved(ns,k=>all[k]),code=vv.version??vv.history.at(-1)?.version;
 const b=P.extractPrimary(raw,all,codec),m=b.name?.match(/Config-\d+/)?.[0];
 const streams=new Map();
 for(const [k,v] of Object.entries(all)){
  const x=k.split('/').at(-1),y=x.replace(/^Config-\d+/,'Config-N');
  if(!keys.has(y)||x.startsWith('Config-')&&(!m||!(x===m||x.startsWith(m+'-'))))continue;
  if(streams.has(y))throw Error('duplicate metadata family');
  streams.set(y,Buffer.from(v));
 }
 for(const [scale,v]of Object.entries(sets)){
  const K=v[id];if(!K?.length)continue;
  const g=scale+':'+code;
  if(!groups.has(g))groups.set(g,[]);
  groups.get(g).push({id,set:new Set(K),streams});
 }
}
function literals(b){
 const hits=new Map(),v=b.toString('latin1'),pattern=/\xff\xff([\x00-\x04])\x00([\x04-\x50])\x00([A-Za-z][A-Za-z0-9_]+)/g;
 for(const m of v.matchAll(pattern)){
  const raw=m[3].slice(0,m[2].charCodeAt(0));
  if(raw.length!==m[2].charCodeAt(0)||!raw.startsWith('mo')||!raw.endsWith('_c'))continue;
  const tag=m[1].charCodeAt(0)+':'+raw;
  if(!hits.has(tag))hits.set(tag,[]);
  hits.get(tag).push(m.index+6+raw.length);
 }
 return hits;
}
const ints=Array.from({length:105},(_,i)=>i+1), encs=[
 ['u8',1,(b,i)=>b[i]],['u16',2,(b,i)=>b.readUInt16LE(i)],['u32',4,(b,i)=>b.readUInt32LE(i)],
 ['f32',4,(b,i)=>b.readFloatLE(i)],['f64',8,(b,i)=>b.readDoubleLE(i)],
 ['f32p',4,(b,i)=>100*b.readFloatLE(i)],['f64p',8,(b,i)=>100*b.readDoubleLE(i)]];
const read=(fn,b,i)=>{const v=fn(b,i),n=Math.round(v);return Math.abs(v-n)<1e-6?n:-1;};
for(const [key,A]of groups){
 if(A.length<3||ints.some(i=>A.every(q=>q.set.has(i))))continue;
 for(const k of keys){
  if(!A.every(v=>v.streams.has(k)))continue;
  const N=Math.min(32768,...A.map(v=>v.streams.get(k).length)),hits=[],relative=[];
  for(const [kind,w,f]of encs)
   for(let i=0;i+w<=N;i++){
    const vals=A.map(q=>read(f,q.streams.get(k),i));
    if(vals.every((v,j)=>A[j].set.has(v)))hits.push([kind,i,vals]);
   }
  const LC=A.map(v=>literals(v.streams.get(k))),names=[...LC[0]].filter(([name,values])=>values.length===1&&LC.every(p=>p.get(name)?.length===1)).map(([name])=>name).sort();
  let checkedRelative=0;
  for(const name of names)for(const [kind,w,f]of encs)
   for(let offset=-64;offset<=128;offset++){
    const at=LC.map(x=>x.get(name)[0]+offset);
    if(!at.every((n,i)=>n>=0&&n+w<=A[i].streams.get(k).length))continue;
    checkedRelative++;
    const vals=A.map((q,i)=>read(f,q.streams.get(k),at[i]));
    if(vals.every((v,j)=>A[j].set.has(v)))relative.push([name,kind,offset,vals]);
   }
  out.push({key,family:k,parts:A.length,scanBytesPerPart:N,matches:hits,anchors:names.length,
            checkedRelative,relativeMatches:relative});
 }
}
console.log(JSON.stringify(out,null,2));
