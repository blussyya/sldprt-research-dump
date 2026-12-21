'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),XT=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const W=new Map(),out=[];
for(const q of JSON.parse(fs.readFileSync(IN)).rows){
 const v=W.get(q.h)??[];v.push(q);W.set(q.h,v);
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
 for(const n of nodes){
  if(n.type!==81)continue;
  const def=N.get(n.values.definition),id=N.get(def?.values.identifier),face=id?.values.string==='FACE_ID_2001';
  if(def?.type!==80||id?.type!==79||(!face&&id.values.string!=='EDGE_ID_2001'))continue;
  const o=N.get(n.values.owner),d=N.get(n.values.fields?.[2]),w=d?.values.values;
  if(!o||o.type!==(face?14:16)||d?.type!==82||!Array.isArray(w)||w.length<5)continue;
  const key=w[1]+':'+(w[2]>>>0),r=out.get(key)??[];
  r.push([face?'face':'edge',w[0],o.values.node_id??o.index,w.slice(4),o.index]);out.set(key,r);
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
  const own=phys.find(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition'))??
    (cfg===0&&phys.filter(x=>/(?:^|\/)Config-\d+-ResolvedFeatures$/i.test(x.name)).length===1?
     phys.find(x=>/^(?:Contents\/)?Partition$/i.test(x.name)):null);
  const siblings=phys.filter(x=>/(?:^|\/)Config-\d+-Partition$/i.test(x.name)&&x!==own);
  const scope=parsed(own);
  for(const r of q.filter(x=>x.i===i)){
   const {a,z,owner,stamp,width,expected}=r;
   assert.equal(dg,r.dg);
   const fr=r.anchor[2],doc=r.anchor[3];
   assert.equal(b.readUInt16LE(a),r.localClass);
   assert.equal(b.readUInt16LE(a+2),0);
   assert.equal(b.readUInt16LE(z),fr);
   assert.equal(b.readUInt16LE(z+2),doc);
   assert(b.readUInt32LE(z+4)===owner&&b.readUInt32LE(z+8)===stamp);
   const key=owner+':'+stamp,p=z+12;
   const variants=[-4,-2,0,2,4].map(s=>Array.from({length:width},(_,k)=>b.readInt32LE(p+s+4*k)));
   const fit=(v,x)=>x[3].length===width&&v.every((k,i)=>k===x[3][i]);
   const measure=(states,control=false)=>{
    const main=[],shifts=[0,0,0,0,0];let stamps=0;
    for(const [j,t,map]of states){
     const A=map.get(key)??[];
     if(A.length)stamps++;
     for(const [k,v]of variants.entries()){
      const hits=A.filter(a=>fit(v,a));
      if(k===2&&hits.length)main.push([j,t,hits.map(x=>x.slice(0,3))]);
      if(k!==2)shifts[k]+=hits.length;
     }
    }
    return {states:states.length,stamps,main,shifts};
   };
   out.push({...r,cfg,native:measure(scope),
    siblings:siblings.slice(0,2).map(x=>[+(/Config-(\d+)-Partition/i.exec(x.name)[1]),measure(parsed(x),true)])});
  }
 }
}
assert.equal(W.size,0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.at-b.at)));
