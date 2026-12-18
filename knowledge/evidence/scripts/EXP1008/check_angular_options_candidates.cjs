'use strict';

const {readFileSync,readdirSync}=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [reader,orig,net,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),H=require(p.join(reader,'src/container/history'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const F=new Map(),seen=new Set(),out=[],stats={};
for(const name of [orig,net]){
 const raw=execFileSync('xz',['-dc',name],{maxBuffer:64*1024*1024});
 for(const f of JSON.parse(raw).rows){
  if(!f.checks.every(q=>q?.same))continue;
  if(!F.has(f.file))F.set(f.file,[]);
  F.get(f.file).push([f.face,f.r,...f.checks.map(q=>q.n)]);
 }
}
const make=values=>{const b=Buffer.alloc(values.length*8);values.forEach((v,i)=>b.writeDoubleLE(v,i*8));return b;};
const access=make([.006,.26179938779915]),tag=Buffer.from('ffff010013006d6f4c656e67746855736572556e6974735f63','hex');
const bump=(o,k)=>o[k]=(o[k]??0)+1;
function readCfg(b){
 const unitAt=b.indexOf(tag);
 const U=unitAt<0?null:[b.readUInt32LE(unitAt+tag.length),b.readDoubleLE(unitAt+tag.length+8)];
 const found=[];
 for(let a=b.indexOf(access);a>=0;a=b.indexOf(access,a+1)){
  const q=a-8;
  if(q<148||b.readUInt32LE(q-32)!==20||b.readUInt32LE(q-28)!==1)continue;
  const f=b.readUInt32LE(q-40),alias=b.readDoubleLE(q-84),half=b.readDoubleLE(q);
  found.push({q,flag:f,pairedValue:alias,constant:half,unitCode:U?.[0]??null,roundingStep:U?.[1]??null});
 }
 return found;
}
for(const [i,root]of roots.entries())for(const n of readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const raw=readFileSync(p.join(root,n)),h=createHash('sha256').update(raw).digest('hex');
 if(seen.has(h))continue;
 seen.add(h);
 const status=stats[i]??={};bump(status,'inputs');
 try{
  const A=P.streams(raw,codec),S=H.saved(Object.keys(A),k=>A[k]),code=S.version??S.history.at(-1)?.version;
  let chosen=null;
  if(F.has(h)){
   const native=Object.fromEntries(Object.entries(A).filter(([key])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(key)));
   const source=P.extractPrimary(raw,native,codec);
   if(source.candidates.length===1||source.chosenBy==='Header2')chosen=source.name?.match(/Config-\d+/)?.[0]??null;
  }
  for(const [k,v]of Object.entries(A)){
   if(!/(?:^|\/)Config-\d+$/.test(k))continue;
   bump(status,'configurations');
   const B=readCfg(Buffer.from(v)),rings=k.split('/').at(-1)===chosen?F.get(h)??[]:[];
   if(!B.length)continue;
   bump(status,'configsWithCandidate');
   out.push({file:h,code,configuration:k.split('/').at(-1),group:i,fields:B,rings});
  }
 }catch(e){bump(status,'unreadable');}
}
const summary={};
for(const r of out)for(const a of r.fields){
 const G=summary[r.group]??={};
 bump(G,'records');
 if(a.constant===.01)bump(G,'point01');
 if(!r.rings.length)continue;
 bump(G,'withMeasuredRings');
 if(a.constant===.01)bump(G,'point01WithMeasuredRings');
 if(a.flag===1)bump(G,'flagOneWithMeasuredRings');
 if(a.flag===1&&a.roundingStep===.0254)bump(G,'flagOneAndStepWithMeasuredRings');
 if(r.rings.some(v=>v.slice(2).every(n=>n===315)))bump(G,'denseWithMeasuredRings');
}
console.log(JSON.stringify({stats,summary,rows:out.sort((a,b)=>a.group-b.group||a.file.localeCompare(b.file)||a.configuration.localeCompare(b.configuration))},null,1));
