'use strict';
const fs=require('node:fs'),P=require('node:path'),a=require('node:assert/strict'),z=require('node:zlib');
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex');
const [R,E,ROOT,PROOF]=process.argv.slice(2).map(x=>P.resolve(x));
const O=require(R+'/src/container/ole'), Z=require(R+'/src/container/modern');
const part=require(R+'/src/parasolid/partition'), X=require(R+'/src/parasolid/xt');
const {delta}=require(E+'/EXP659/delta_with_forks.cjs');
const q=JSON.parse(fs.readFileSync(PROOF)),out=[];
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
function inspect(nodes,v,shifted){
 const N=new Map(nodes.map(n=>[n.index,n])),named=new Map(),planes=[];
 for(const n of nodes){
  if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const words=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(words[1]!==161)continue;
  named.set(n.values.owner,words[0]);
 }
 for(const n of nodes){
  if(n.type!==14)continue;
  const s=N.get(n.values.surface),sh=N.get(n.values.shell)||N.get(n.values.front_shell);
  if(s?.type===50&&sh?.values.body&&s.values.normal&&s.values.pvec)planes.push([n.index,sh.values.body,s.values.pvec,s.values.normal]);
 }
 const matching=[],controls=[],shiftControls=[];
 for(const [i,bi,p,n]of planes){
  if(!named.has(i))continue;
  for(const [j,bj,o,m]of planes){
   if(bi!==bj||i===j||named.has(j)&&i>j)continue;
   const nn=Math.hypot(...n),mm=Math.hypot(...m),cross=Math.hypot(n[0]*m[1]-n[1]*m[0],n[1]*m[2]-n[2]*m[1],n[2]*m[0]-n[0]*m[2]);
   if(!(nn>0&&mm>0)||cross>1e-12*nn*mm)continue;
   const d=Math.abs(n.reduce((s,x,k)=>s+x*(o[k]-p[k]),0))/nn;
   if(d<=1e-9)continue;
   if(Math.abs(d-v)<=1e-9)matching.push([i,j,named.has(j)]);
   if(Math.abs(d-v-1e-6)<=1e-9)controls.push([i,j,named.has(j)]);
   for(const [k,s]of shifted.entries())if(s!==null&&Math.abs(d-s)<=1e-9)shiftControls.push([i,j,k]);
  }
 }
 return [named.size,planes.filter(p=>named.has(p[0])).length,matching,controls,shiftControls];
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const raw=fs.readFileSync(P.join(ROOT,f)),h=sha(raw);
 if(q[0][0]!==h)continue;
 const o=Z.isOLE2(raw)?O.read(raw):null;
 const all=o?o.entries.filter(e=>e.type===2):Z.readDirectory(raw);
 function read(e){
  a(/^(?:Contents\/)?Config-\d+-(?:ResolvedFeatures|Partition)$/.test(e.name));
  if(o)return Buffer.from(o.stream(e));
  const t=z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  a.equal(t.length,e.size);a.equal(Z.crc32(t),e.crc);return t;
 }
 const RF=all.filter(e=>/(?:^|\/)Config-\d+-ResolvedFeatures$/.test(e.name)).map(e=>[e,sha(read(e))]);
 for(const [,i,c,b,rf,v,shifted] of q){
  const matches=RF.filter(x=>x[1]===rf);
  a.equal(matches.length,1);
  const e=matches[0][0],n=Number(e.name.match(/Config-(\d+)-/)[1]),q0=all.find(s=>s.name===e.name.replace(/ResolvedFeatures$/,'Partition'));
  const blocks=part.sections(read(q0),0,codec);
  a(!blocks.error);
  const states=[];
  for(let k=0;k<blocks.out.length;k++){
   const s=blocks.out[k];if(s.kind!=='partition')continue;
   const data=Buffer.from(s.body),x=X.parse(data,true);
   a(!x.error&&x.terminated&&x.consumed===x.total);
   states.push([k,null,inspect(x.nodes,v,shifted)]);
   if(blocks.out[k+1]?.kind==='deltas'){
    const stages=[];
    const d=delta(Buffer.from(blocks.out[k+1].body),{bytes:data,parsed:x},X,(g,L)=>stages.push([k,g.id,inspect([...L.values()],v,shifted)]));
    if(!d.error&&!Object.keys(d.mismatch??{}).length)states.push(...stages);
   }
  }
  out.push([i,n,b,states]);
 }
 break;
}
a.equal(out.length,q.length);
console.log(JSON.stringify(out.sort((a,b)=>a[0]-b[0])));

