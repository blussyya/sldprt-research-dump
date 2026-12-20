'use strict';
const fs=require('node:fs'),P=require('node:path'),assert=require('node:assert/strict'),z=require('node:zlib'),crypto=require('node:crypto');
const [R,E,ROOT,PROOF]=process.argv.slice(2).map(x=>P.resolve(x));
const Z=require(R+'/src/container/modern'),O=require(R+'/src/container/ole'),T=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(E+'/EXP659/delta_with_forks.cjs');
const q=JSON.parse(fs.readFileSync(PROOF));
const C={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};
const match=[];
function exact(x){
 assert(Number.isFinite(x));
 const b=Buffer.alloc(8);b.writeDoubleLE(x);
 const u=b.readBigUInt64LE(),e=Number((u>>52n)&2047n),sign=u>>63n?-1n:1n,frac=u&((1n<<52n)-1n);
 return sign*(e?((1n<<52n)|frac)<<BigInt(e-1):frac);
}
function relation(a,b){
 if(a?.name!=='PLANE'||b?.name!=='PLANE')return null;
 const n=a.values.normal.map(exact),m=b.values.normal.map(exact);
 const d=b.values.pvec.map((x,i)=>exact(x)-exact(a.values.pvec[i]));
 const parallel=n.every((x,i)=>m.every((y,j)=>x*y===n[j]*m[i]));
 const samePosition=n.reduce((s,x,i)=>s+x*d[i],0n)===0n;
 return {parallel,samePosition,coincident:parallel&&samePosition};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f))continue;
 const b=fs.readFileSync(P.join(ROOT,f)),h=crypto.createHash('sha256').update(b).digest('hex');
 if(h!==q.h)continue;
 const o=Z.isOLE2(b)?O.read(b):null;
 const all=o?o.entries.filter(x=>x.type===2):Z.readDirectory(b);
 const saved=all.filter(x=>/^(Contents\/)?(?:Config-\d+-Partition|SWIFT\/Config-?\d+-Schema\d+)$/i.test(x.name));
 function read(e){
  assert(saved.includes(e));
  if(o)return Buffer.from(o.stream(e));
  const v=z.inflateRawSync(b.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
  assert.equal(v.length,e.size);assert.equal(Z.crc32(v),e.crc);return v;
 }
 const sw=saved.filter(e=>new RegExp('^SWIFT/Config-?'+q.cfg+'-Schema'+q.serial+'$','i').test(e.name));
 assert.equal(sw.length,1);assert.equal(crypto.createHash('sha256').update(read(sw[0])).digest('hex'),q.schemaHash);
 for(const e of saved.filter(e=>/-Partition$/i.test(e.name))){
  const cfg=Number(e.name.match(/Config-(\d+)-Partition/i)[1]);
  const p=T.sections(read(e),0,C);assert(!p.error);
  for(const [i,section]of p.out.entries()){
   if(section.kind!=='partition')continue;
   const b=Buffer.from(section.body),x=X.parse(b,true);
   assert(!x.error&&x.terminated&&x.consumed===x.total);
   function inspect(nodes,stage){
    const N=new Map(nodes.map(x=>[x.index,x])),o=[];
    for(const n of nodes){
      if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
      const w=N.get(n.values.fields[2])?.values?.values,g=N.get(n.values.owner);
      if(g?.type!==14||!w||w.length<5||w[1]!==q.owner)continue;
      const support=N.get(g.values.surface);
      const ignore=new Set(['node_id','owner','attributes_groups','next','previous','geometric_owner']);
      const fields=support?Object.fromEntries(Object.entries(support.values).filter(([k])=>!ignore.has(k))):null;
      const sig=fields?crypto.createHash('sha256').update(JSON.stringify(fields)).digest('hex'):null;
      o.push([g.values.node_id,w[0],(w[2]>>>0)===q.stamp,w[4]===q.word,q.shifted?.map(u=>w[4]===u)??[],
        (w[2]>>>0)===q.stamp&&w[4]===q.word?[support?.index??null,support?.name??null,sig]:null]);
    }
    const accepted=o.filter(x=>x[5]);
    const cmp=accepted.length===2?relation(N.get(accepted[0][5][0]),N.get(accepted[1][5][0])):null;
    return [cfg,i,stage,o,cmp];
   }
   match.push(inspect(x.nodes,null));
   if(p.out[i+1]?.kind==='deltas'){
      const pending=[];
      const u=delta(Buffer.from(p.out[i+1].body),{bytes:b,parsed:x},X,(j,n)=>pending.push(inspect([...n.values()],j.id)));
      if(!u.error&&!Object.keys(u.mismatch??{}).length)match.push(...pending);
   }
  }
 }
 break;
}
assert(match.length);
console.log(JSON.stringify({h:q.h,cfg:q.cfg,owner:q.owner,rows:match}));



