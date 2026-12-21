'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib');
const {createHash}=require('node:crypto');
const [R,S,ROOT]=process.argv.slice(2).map(p=>path.resolve(p));
const M=require(R+'/src/container/modern'),O=require(R+'/src/container/ole');
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const H=b=>createHash('sha256').update(b).digest('hex');
const F='4df87793ea6cdab26e3d6a06afcec2aa9a589474b5557ffa35a5b04fa09de23d';
const fixed=new Set(['Header2','CMgr','config-0','Config-0-ResolvedFeatures']);
let done=false;
for(const base of ['test files original','test files online','test files new'].map(x=>path.join(ROOT,x)))for(const f of fs.readdirSync(base,{recursive:true}).sort()){
 if(done||!/\.sldprt$/i.test(f))continue;
 const b=fs.readFileSync(path.join(base,f)),h=H(b);
 if(h!==F)continue;done=true;
 const A=L.archive(b),o=M.isOLE2(b)?O.read(b):null,E=o?o.entries.filter(e=>e.type===2):M.readDirectory(b);
 const nn=A.names.filter(n=>/^(?:Contents\/)?Config-0-(?:Partition|FeatureBodies\/LocalBodies)$/i.test(n));
 assert.equal(nn.length,2);
 const digests=Object.fromEntries(nn.map(n=>[n,H(A.read(n))]));
 const docs={};
 for(const e of E.filter(e=>fixed.has(e.name))){
   const q=o?Buffer.from(o.stream(e)):z.inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
   assert.equal(q.length,e.size);if(!o)assert.equal(M.crc32(q),e.crc);
   docs[e.name]=[E.indexOf(e),H(q),q.toString('base64')];
 }
 const safe={...A,names:nn,read(n){assert(nn.includes(n));return A.read(n);}};
 const src=L.sourceRows(safe,{ids:[0]},false).get(0);
 assert(src.primary.length===1&&src.local.length===1&&src.primary[0].parsed.terminated&&src.local[0].parsed.terminated);
 assert.equal(src.primary[0].rows.length,0);
 const local=src.local[0],bs=local.rows;
 assert.equal(bs.length,1);assert.equal(bs[0].member,1);assert.equal(bs[0].modifier,17);assert.equal(bs[0].faces,4);
 const N=new Map(local.parsed.nodes.map(n=>[n.index,n]));
 const body=bs[0].ptr;
 const faces=local.parsed.nodes.filter(f=>f.type===14&&[f.values.shell,f.values.front_shell].some(n=>N.get(n)?.values.body===body));
 assert.equal(faces.length,4);
 const attrs=[];
 for(const a of local.parsed.nodes){
  if(a.type!==81||!faces.some(f=>f.index===a.values.owner))continue;
  const lbl=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
  if(lbl!=='FACE_ID_2001')continue;
  const v=a.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  attrs.push([a.values.owner,a.index,v]);
 }
 console.log(JSON.stringify({h,code:A.code,docs,digests,local:{body:bs[0],faces:faces.map(f=>[f.index,N.get(f.values.surface)?.name]),attrs}}));
}
assert(done);
