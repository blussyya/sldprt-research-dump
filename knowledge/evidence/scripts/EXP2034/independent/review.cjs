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
function names(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),out=new Map();
 const asc=(start,type,next,prev=null)=>{
  const r=[],seen=new Set();let last=0,k=start;
  while(k){
   const q=N.get(k);
   if(seen.has(k)||q?.type!==type||prev&&q.values[prev]!==last)return null;
   seen.add(k);r.push(q);last=k;k=q.values[next];
  }
  return r;
 };
 const guards=new Map();
 for(const B of nodes.filter(x=>x.type===12)){
  const regions=asc(B.values.region,19,'next','previous');
  if(!regions?.length||regions.some(r=>r.values.body!==B.index))continue;
  for(const region of regions){
   const shells=asc(region.values.shell,13,'next');
   if(!shells?.length||shells.some(q=>q.values.region!==region.index||q.values.body&&q.values.body!==B.index))continue;
   for(const sh of shells)for(const [head,next,prev,faceSlot] of [['face','next','previous','shell'],['front_face','next_front','previous_front','front_shell']]){
    const faces=asc(sh.values[head],14,next,prev);if(!faces||faces.some(f=>f.values[faceSlot]!==sh.index))continue;
    for(const f of faces){
     const a=guards.get(f.index)??[];a.push([B.index,faceSlot]);guards.set(f.index,a);
    }
   }
  }
 }
 function edges(f,body){
  const a=asc(f.values.loop,15,'next');
  if(!a?.length||a.some(l=>l.values.face!==f.index))return null;
  const e=new Set();
  for(const l of a){
   const head=l.values.fin,u=new Set();let j=head;
   while(j&&!u.has(j)){
    u.add(j);const q=N.get(j),n=N.get(q?.values.forward),r=N.get(q?.values.edge),p=N.get(q?.values.other);
    if(q?.type!==17||q.values.loop!==l.index||n?.type!==17||n.values.backward!==j)return null;
    if(!r&&!p&&q.values.vertex&&u.size===1&&n.index===j){j=n.index;continue;}
    if(r?.type!==16||r.values.owner!==body||p?.type!==17||p.values.edge!==r.index||p.values.other!==j)return null;
    e.add(r.index);j=n.index;
   }
   if(!head||j!==head)return null;
  }
  return [...e].sort((a,b)=>a-b);
 }
 for(const t of nodes.filter(x=>x.type===81)){
  const def=N.get(t.values.definition),id=N.get(def?.values.identifier),f=N.get(t.values.owner),w=N.get(t.values.fields?.[2]);
  if(def?.type!==80||id?.type!==79||id.values.string!=='FACE_ID_2001'||f?.type!==14||w?.type!==82)continue;
  const [type,feature,stamp,zero,val]=w.values.values;
  if(w.values.values.length!==5||type!==72||zero!==0||![1,2].includes(val))continue;
  const g=guards.get(f.index)??[],ids=new Set(g.map(x=>x[0]));
  const body=ids.size===1&&g.some(x=>x[1]==='shell')&&g.some(x=>x[1]==='front_shell')?[...ids][0]:null;
  const vals=out.get(feature+':'+(stamp>>>0))??[];
  vals.push({id:f.index,node:f.values.node_id,attr:t.index,body,val,edges:body!==null?edges(f,body):null});
  out.set(feature+':'+(stamp>>>0),vals);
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
   const pairs=[];let fullStates=0;
   for(const [j,t,M] of scope){
    const f=M.get(key)??[];
    const a1=f.filter(q=>q.val===1),a2=f.filter(q=>q.val===2);
    if(!a1.length||!a2.length)continue;
    fullStates++;
    for(const x of a1)for(const y of a2){
      const share=x.edges&&y.edges?x.edges.filter(n=>y.edges.includes(n)):null;
      pairs.push([j,t,x,y,share]);
    }
   }
   out.push({h,i,cfg,code,a,z,states:scope.length,fullStates,pairs});
  }
 }
}
assert(W.size===0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
