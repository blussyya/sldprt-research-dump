'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {alternate}=require('../EXP895/read_short_arc_backups.cjs');
const [root,maps,reader,evidence]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition');
const {Reader,READ}=require('../EXP079/archive');
require('../EXP079/classes');
delete process.env.TRACE;

function parse(b,w,tag,start,version){
 const first=b.readUInt16LE(w);
 let n=2,seed=60000;
 const literal=first===65535;
 if(literal){
  const size=b.readUInt16LE(w+4);n=6+size;
  if(b.toString('ascii',w+6,w+n)!=='moPointBackedUpData_c')return null;
  tag=b.readUInt16LE(w+n+24);
  if(tag<0x8000||tag>=0xffff)return null;
  seed=tag&0x7fff;
 }
 const R=new Reader(b,seed,literal?{}:{[tag&0x7fff]:'moPointBackedUpData_c'}),x={};
 R.p=w;R.legacy=version<9000;R.saveCode=version;
 try{READ.moLineBackedUpData_c(R,x);}catch{return null;}
 const y=x.p?.next;
 if(!x.p?.p||!y?.p||y.next!==null||y.at!==w+n+24||b.readUInt16LE(y.at)!==tag)return null;
 if(R.p-w>1024)return null;
 if(x.p.p[2]!==0||y.p[2]!==0||Math.hypot(...x.p.p.map((u,i)=>u-y.p[i]))<=1e-9)return null;
 if(![...x.p.p,...y.p].every(q=>Number.isFinite(q)))return null;
 const fs=[[start,w,'lineClass']];
 for(const o of [x.p,y]){
  const h=o.at===w?n:2;
  fs.push([o.at,o.at+h,'pointTag'],[o.at+h,o.at+h+24,'pointMetres']);
  const a=o.next?.end??o.at+h+26;
  if(!o.next)fs.push([o.at+h+24,o.at+h+26,'nullNext']);
  fs.push([a,a+4,'pointWordUnknown'],[a+4,o.end,'pointLabel']);
 }
 if(x.a===0)fs.push([x.p.end,x.p.end+2,'lineTrailerUnknown'],[x.p.end+2,R.p,'lineLabel']);
 fs.sort((a,b)=>a[0]-b[0]);
 if(!fs.every(([a,z],i)=>a===(i?fs[i-1][1]:start)&&z>a)||fs.at(-1)[1]!== (x.a===0?R.p:x.p.end))return null;
 if(literal){
  for(const offset of [-1,1]){
   const wrong=new Reader(b,seed+offset,{});wrong.p=w;wrong.saveCode=version;wrong.legacy=version<9000;
   assert.throws(()=>READ.moLineBackedUpData_c(wrong,{}));
  }
 }
 return {at:start,end:x.a===0?R.p:x.p.end,fields:fs,offsets:[x.p.at+n,y.at+2],pointTag:tag,pointLiteral:literal,footerClosed:x.a===0};
}

const idx=JSON.parse(fs.readFileSync(evidence)),out=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
 const W=idx.filter(x=>x.file===file);if(!W.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 for(const r of W){
  const b=Buffer.from(S[map.streams[r.stream].name]),a=r.arc,w=a+6+b.readUInt16LE(a+4);let t=b.readUInt16LE(w);
  assert(alternate(raw,map,r.stream).equals(b));
  const first=parse(b,w,t,a,r.version),possible=[],tags=new Set();
  assert(first);
  t=first.pointTag;
  const needle=Buffer.from([t&0xff,t>>8]);
  for(let w=b.indexOf(needle,first.end+2);w>=0&&w+52<b.length;w=b.indexOf(needle,w+2)){
   if(b.readUInt16LE(w+26)!==t)continue;
   const a=w-2,k=b.readUInt16LE(a);
   if(k<0x8000||k>=0xffff||k===t)continue;
   const q=parse(b,w,t,a,r.version);
   if(q?.footerClosed){possible.push({tag:k,...q});tags.add(k);}
  }
  assert(tags.size<=1);
  assert(possible.every((x,i)=>!i||x.at>=possible[i-1].end));
  if(first.pointLiteral&&tags.size)assert(tags.has(t-2));
  out.push({file,version:r.version,stream:r.stream,[first.footerClosed?'literal':'partialLiteral']:first,pointTag:t,tags:[...tags],possible});
 }
}
console.log(JSON.stringify(out,null,2));
