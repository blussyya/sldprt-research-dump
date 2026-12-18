'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {Reader,READ}=require('../EXP079/archive');
require('../EXP079/classes');
delete process.env.TRACE;

const T=1e-9;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));

function alternate(raw,map,id){
 const a=[];
 for(const [x,y,k,i,j]of map.spans){
  if(i!==id)continue;
  if(k==='stream'||k==='miniStream')a.push([j,raw.subarray(x,y)]);
  else if(k==='deflate')a.push([0,z.inflateRawSync(raw.subarray(x,y))]);
 }
 return Buffer.concat(a.sort((x,y)=>x[0]-y[0]).map(x=>x[1]));
}

function record(b,w,tag,version){
 const r=new Reader(b,60000,{[tag&0x7fff]:'moPointBackedUpData_c'}),x={};
 r.p=w;r.saveCode=version;r.legacy=false;
 try{READ.moArcBackedUpData_c(r,x);}catch(_){return null;}
 const u=x.p?.p,v=x.p?.next?.p,c=x.centre?.p;
 if(!u||!v||!c||![u,v,c].every(a=>a.every(q=>Number.isFinite(q)&&Math.abs(q)<1)))return null;
 const radius=dist(u,c),residual=Math.abs(radius-dist(v,c));
 if(!(radius>T&&residual<=T)||x.p.next.next!==null||x.centre.next!==null||x.p.end!==x.centre.at)return null;
 for(const q of [x.p,x.p.next,x.centre])
  if(b.readUInt16LE(q.at)!==tag)return null;
 if(r.p-w>1024||x.p.next.at!==w+26)return null;
 const fields=[[w-2,w,'shortArcClassTag']];
 for(const q of [x.p,x.p.next,x.centre]){
  fields.push([q.at,q.at+2,'pointClassTag'],[q.at+2,q.at+26,'pointMetres']);
  const a=q.next?.end??q.at+28;
  if(!q.next)fields.push([q.at+26,q.at+28,'nullNext']);
  fields.push([a,a+4,'pointWordUnknown'],[a+4,q.end,'pointLabel']);
 }
 fields.push([x.centre.end,x.centre.end+7,'arcTailUnknown'],[x.centre.end+7,r.p,'arcLabel']);
 fields.sort((a,b)=>a[0]-b[0]);
 assert(fields.every(([a,z],i)=>a===(i?fields[i-1][1]:w-2)&&z>a));
 assert.equal(fields.at(-1)[1],r.p);
 return {at:w-2,end:r.p,residual,distinctEnds:dist(u,v)>T,fields};
}

function check(b,scope){
 const w=scope.arc+6+b.readUInt16LE(scope.arc+4),tag=b.readUInt16LE(w);
 assert.equal(b.toString('ascii',scope.arc+6,w),'moArcBackedUpData_c');
 assert(tag>=0x8000&&tag<0xffff);
 const pattern=Buffer.from([tag&0xff,tag>>8]),found=[],matches=new Set();
 for(let w=b.indexOf(pattern,scope.end+2);w>=0&&w+78<b.length;w=b.indexOf(pattern,w+2)){
  if(b.readUInt16LE(w+26)!==tag)continue;
  const q=b.readUInt16LE(w-2);
  if(q<0x8000||q>=0xffff||q===tag)continue;
  const x=record(b,w,tag,scope.version);
  if(!x)continue;
  matches.add(q);found.push(x);
 }
 assert(matches.size<=1);
 const tagWord=[...matches][0]??null;
 assert(found.every((x,i)=>!i||x.at>=found[i-1].end));
 const notArcWord=[-1,1].map(shift=>{
  if(tagWord===null)return 0;
  let matches=0;
  const needle=Buffer.from([(tagWord+shift)&0xff,(tagWord+shift)>>8,tag&0xff,tag>>8]);
  for(let a=b.indexOf(needle,scope.end);a>=0&&a+80<b.length;a=b.indexOf(needle,a+2))
   matches+=!!record(b,a+2,tag,scope.version);
  return matches;
 });
 assert(notArcWord.every(x=>x===0));
 return {file:scope.file,version:scope.version,stream:scope.stream,literalAt:scope.arc,shortTag:tagWord,
  pointTag:tag,shiftedTagsPassing:notArcWord,rows:found};
}

module.exports={alternate,check};

if(require.main===module){
 const [root,maps,reader,evidence]=process.argv.slice(2).map(x=>p.resolve(x));
 const P=require(reader+'/src/parasolid/partition');
 const scopes=JSON.parse(fs.readFileSync(evidence)),out=[];
 for(const name of fs.readdirSync(root,{recursive:true})){
  if(!/\.sldprt$/i.test(name))continue;
  const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
  const W=scopes.filter(x=>x.file===file);if(!W.length)continue;
  const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
  for(const r of W){
   const b=alternate(raw,m,r.stream);
   assert(b.equals(Buffer.from(S[m.streams[r.stream].name])));
   out.push(check(b,r));
  }
 }
 assert.equal(out.length,scopes.length);
 console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.literalAt-b.literalAt),null,2));
}
