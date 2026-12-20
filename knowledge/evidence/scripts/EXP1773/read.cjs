'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const H=require('node:crypto').createHash;
const [R,S,ORIGINAL,SCOPE,GUARDS,ACTIVE]=process.argv.slice(2).map(x=>path.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),M=require(R+'/src/container/modern');
const sum=b=>H('sha256').update(b).digest('hex');
const wanted=new Map(), defs=new Map();
for(const [h,i,c,k,a,z0] of JSON.parse(fs.readFileSync(SCOPE))){
 const rows=wanted.get(h)??[];rows.push({h,i,c,k,a,z:z0});wanted.set(h,rows);
}
for(const x of JSON.parse(fs.readFileSync(GUARDS)).rows.filter(x=>x.g==='original')){
 const m=defs.get(x.h)??new Map();m.set(x.cfg,x);defs.set(x.h,m);
}
const active=new Map(JSON.parse(fs.readFileSync(ACTIVE)).rows.filter(x=>x.g==='original').map(x=>[x.h,x]));
const rows=[];
for(const f of fs.readdirSync(ORIGINAL,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(ORIGINAL,f)),h=sum(raw),sc=wanted.get(h);
 if(!sc)continue;
 wanted.delete(h);
 const a=L.archive(raw),ole=M.isOLE2(raw)?O.read(raw):null;
 const dirs=ole?ole.entries.filter(e=>e.type===2):M.readDirectory(raw);
 const typed=new Map(), checked=defs.get(h),owner=active.get(h)?.active?.id??null;
 const modelStamps=a.exact('ModelStamps'),ms=modelStamps&&a.read(modelStamps);
 assert(ms&&ms.length===12);
 for(const [i,e] of dirs.entries()){
  const m=/^(?:Contents\/)?Config-(\d+)-ModelHeader$/i.exec(e.name);
  const k=m?'Config-N-ModelHeader':/^(?:Contents\/)?Header2$/i.test(e.name)?'Header2':null;
  if(!k)continue;
  const id=m?Number(m[1]):-1,x=checked?.get(id);
  if(!x)continue;
  const matches=a.names.filter(n=>k==='Header2'?/^(?:Contents\/)?Header2$/i.test(n):new RegExp('^(?:Contents/)?Config-'+id+'-ModelHeader$','i').test(n));
  assert.equal(matches.length,1);
  const b=a.read(matches[0]);
  if(ole)assert(b.equals(Buffer.from(ole.stream(e))));
  else assert(b.equals(z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size})));
  assert.equal(sum(b),x.digest);
  const u=p=>b.readUInt32LE(p);
  assert(x.after>=16&&x.after+x.length===b.length&&u(x.after-16)===ms.readUInt32LE(8)&&u(x.after-4)===ms.readUInt32LE(0));
  assert(!typed.has(id));
  typed.set(id,{b,after:x.after,i,k,id,scope:x.scope,digest:x.digest});
 }
 for(const x of sc){
  const q=[...typed.values()].find(q=>q.i===x.i);
  assert(q&&q.k===x.k&&q.after===x.a&&q.b.length===x.z&&a.code===x.c);
  const role=owner===null?'independent active unavailable':q.id<0?'primary Header2 for checked active':q.id===owner?'active numbered header':'sibling numbered header';
  const peers=[];
  for(const p of typed.values()){
   if(p.id===q.id||q.id>=0&&p.id>=0)continue;
   const a=q.b.subarray(q.after),b=p.b.subarray(p.after);
   peers.push([p.id,p.i,p.digest,b.length,a.length===b.length&&a.equals(b)]);
  }
  rows.push({h,i:x.i,code:x.c,kind:x.k,headerId:q.id,archiveScope:q.scope,active:owner,role,after:x.a,end:x.z,digest:q.digest,peers});
 }
}
assert.equal(wanted.size,0);
rows.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i);
console.log(JSON.stringify(rows));
