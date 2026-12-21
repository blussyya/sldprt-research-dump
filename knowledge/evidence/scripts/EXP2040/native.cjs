'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,IN]=process.argv.slice(2).map(x=>path.resolve(x));
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),XT=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex'),codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const W=new Map(),out=[];
for(const row of JSON.parse(fs.readFileSync(IN)).rows){
 const v=W.get(row[0])??[];v.push(row);W.set(row[0],v);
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
  const o=N.get(n.values.owner),d=N.get(n.values.fields?.[2]),w=d?.values.values,pl=N.get(o?.values.surface);
  if(!face||o?.name!=='FACE'||pl?.name!=='PLANE'||d?.type!==82||!Array.isArray(w)||w[3]!==0||w.length!==7)continue;
  const ow=whichBody(o,N);if(ow===null)continue;
  const key=w[1]+':'+(w[2]>>>0),v=out.get(key)??[];
  v.push([w[0],w.slice(4),o.index,ow,pl.index,pl.values.pvec,pl.values.normal,o.values.sense,pl.values.sense]);out.set(key,v);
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
 for(const i of new Set(q.map(x=>x[1]))){
  const e=phys[i],m=/(?:^|\/)Config-(\d+)-ResolvedFeatures$/i.exec(e?.name??'');assert(m);
  const cfg=+m[1],b=read(e),dg=hash(b);
  const own=phys.filter(x=>x.name===e.name.replace(/-ResolvedFeatures$/i,'-Partition'));
  const scope=own.length===1?parsed(own[0]):[];
  for(const row of q.filter(x=>x[1]===i)){
   const [h,ii,code,cc,a,z,p,rf,leaf,ty]=row;
   assert(cfg===cc&&dg===rf&&leaf+12===a&&p+48<=z);
   const owner=b.readUInt32LE(leaf-8),stamp=b.readUInt32LE(leaf-4),key=owner+':'+stamp;
   const w=[0,4,8].map(k=>b.readInt32LE(leaf+k));
   const v=(p)=>[0,8,16].map(k=>b.readDoubleLE(p+k));
   const actual=[v(p),v(p+24)];
   const same=(u,o)=>u.every((x,i)=>Object.is(x,o[i]));
   const bits=(u,r)=>same(u[0],r[5])?[1,-1].filter(k=>same(u[1],r[6].map(v=>k*v))):[];
   const named=(r)=>(ty===null?([81,83].includes(r[0])):r[0]===ty)&&r[1].every((x,i)=>x===w[i]);
   const facts=[],shift=[0,0,0,0],otherOwners=new Map();let candidates=0,other=0,ownPosition=0;
   for(const [j,t,map]of scope){
    const A=(map.get(key)??[]).filter(named);candidates+=A.length;
    for(const r of A){
      const signs=bits(actual,r);
      if(same(actual[0],r[5]))ownPosition++;
      if(signs.length)facts.push([j,t,r[2],r[3],r[4],signs,r[7],r[8]]);
      for(const [ix,d]of [-4,-2,2,4].entries())if(bits([v(p+d),v(p+24+d)],r).length)shift[ix]++;
    }
    for(const [k,V]of map)if(k!==key){const v=V.filter(r=>bits(actual,r).length);other+=v.length;if(v.length)otherOwners.set(k,(otherOwners.get(k)??0)+v.length);}
   }
   out.push({h,i,cfg,code,a,z,p,own:own.length,states:scope.length,candidates,ownPosition,other,otherOwners:[...otherOwners.entries()].sort((a,b)=>a[0].localeCompare(b[0])),facts,shift});
  }
 }
}
assert(W.size===0);
console.log(JSON.stringify(out.sort((a,b)=>a.h.localeCompare(b.h)||a.i-b.i||a.a-b.a)));
