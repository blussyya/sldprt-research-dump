'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),XT=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const W=new Map(),out=[];
for(const [h,i,code,cfg,a,z,rfSHA256] of JSON.parse(fs.readFileSync(IN)).rows){
 const v=W.get(h)??[];v.push({h,i,code,cfg,a,z,rfSHA256});W.set(h,v);
}
function readStates(b,inspect){
 const Q=P.sections(b,0,codec);
 if(Q.error)return;
 for(const [j,t]of Q.out.entries()){
  if(t.kind!=='partition')continue;
  const bytes=Buffer.from(t.body),V=XT.parse(bytes,true);
  if(V.error||!V.terminated||V.total!==V.consumed)continue;
  inspect(V.nodes,j,null);
  if(Q.out[j+1]?.kind!=='deltas')continue;
  const pending=[];
  const r=delta(Buffer.from(Q.out[j+1].body),{bytes,parsed:V},XT,(g,M)=>pending.push([g.id,[...M.values()]]));
  if(!r.error&&!Object.keys(r.mismatch??{}).length)for(const [step,n] of pending)inspect(n,j,step);
 }
}
function whichBody(f,N){
 const roots=[['shell','face','next','previous'],['front_shell','front_face','next_front','previous_front']];
 const body=new Set();
 for(const [k,head,next,prev] of roots){
  const s=N.get(f.values[k]),r=N.get(s?.values.region);
  if(s?.name!=='SHELL'||r?.name!=='REGION')return null;
  const ids=[s.values.body,r.values.body].filter(Boolean);
  if(!ids.length||ids.some(i=>N.get(i)?.name!=='BODY'))return null;
  for(const i of ids)body.add(i);
  let i=s.values[head],last=0,found=false;const seen=new Set();
  while(i){
   const n=N.get(i);
   if(seen.has(i)||n?.name!=='FACE'||n.values[k]!==s.index||n.values[prev]!==last)return null;
   if(i===f.index)found=true;
   seen.add(i);last=i;i=n.values[next];
  }
  if(!found)return null;
 }
 return body.size===1?body.values().next().value:null;
}
function names(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),out=new Map();
 for(const n of nodes){
  if(n.type!==81)continue;
  const def=N.get(n.values.definition),id=N.get(def?.values.identifier),face=id?.values.string==='FACE_ID_2001';
  if(def?.type!==80||id?.type!==79||(!face&&id.values.string!=='EDGE_ID_2001'))continue;
  const o=N.get(n.values.owner),d=N.get(n.values.fields?.[2]),w=d?.values.values;
  if(!o||!face||o.type!==14||d?.type!==82||!Array.isArray(w)||w[3]!==0||w.length!==5||w[0]!==72)continue;
  const ow=whichBody(o,N);
  if(ow===null)continue;
  const key=w[1]+':'+(w[2]>>>0),r=out.get(key)??[];
  r.push([face?'face':'edge',w[0],o.values.node_id??o.index,w.slice(4),o.index,ow]);out.set(key,r);
 }
 return out;
}
for(const rel of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(ROOT,rel)),h=hash(raw),q=W.get(h);
 if(!q)continue;W.delete(h);
 const ole=Z.isOLE2(raw)?O.read(raw):null,phys=ole?ole.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const safe=/^(?:(?:Contents\/)?Config-\d+-(?:ResolvedFeatures|Partition)|(?:Contents\/)?Partition)$/i;
 function read(e){
  assert(e&&safe.test(e.name));
  if(ole)return Buffer.from(ole.stream(e));
  const b=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(b.length,e.size);assert.equal(Z.crc32(b),e.crc);return b;
 }
 const cache=new Map();
 function parsed(e){
  if(!cache.has(e)){
   const rows=[];if(e)readStates(read(e),(nodes,j,step)=>rows.push([j,step,names(nodes)]));
   cache.set(e,rows);
  }
  return cache.get(e);
 }
 for(const i of new Set(q.map(x=>x.i))){
  const e=phys[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');assert(m);
  const cfg=+m[1],b=read(e),dg=hash(b);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition'));
  const scope=own.length===1?parsed(own[0]):[];
  for(const rr of q.filter(x=>x.i===i)){
   const {a,z,code}=rr;assert(cfg===rr.cfg&&dg===rr.rfSHA256&&z-a===44);
   assert(b.subarray(a,a+16).equals(b.subarray(a+20,a+36))&&b.readUInt32LE(a+16)===1&&b.readUInt32LE(a+36)===2);
   const owner=b.readUInt32LE(a+8),stamp=b.readUInt32LE(a+12),key=owner+':'+stamp;
   const word=x=>x[0]==='face'&&x[1]===72&&x[3].length===1;
   const facts=[],shift=[0,0,0,0];let sameBodyDistinctFace=0,wrongOwner=0;
   for(const [j,t,map]of scope){
    const A=(map.get(key)??[]).filter(word);
    const hit=[1,2].map(n=>A.filter(x=>x[3][0]===n).map(x=>[x[0],x[1],x[2],x[4],x[5]]));
    if(hit.some(x=>x.length))facts.push([j,t,hit]);
    if(hit[0].some(a=>hit[1].some(b=>a[3]!==b[3]&&a[4]===b[4])))sameBodyDistinctFace++;
    for(const [name,rows]of map)if(name!==key)wrongOwner+=rows.filter(r=>r[3][0]===1||r[3][0]===2).length;
    for(const [ix,d] of [-4,-2,2,4].entries()){
      const mx=[a+d,a+20+d].map(p=>map.get(b.readUInt32LE(p+8)+':'+b.readUInt32LE(p+12))??[]);
      if(mx.every((x,k)=>x.some(x=>word(x)&&x[3][0]===b.readInt32LE(a+20*k+16+d))))shift[ix]++;
    }
   }
   out.push({h,i,cfg,code,a,z,own:own.length,states:scope.length,facts,shift,sameBodyDistinctFace,wrongOwner});
  }
 }
}
assert(W.size===0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
