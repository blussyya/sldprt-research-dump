'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(v=>p.resolve(v));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const dir=p.join(root,'test files online');
const f=fs.readdirSync(dir,{recursive:true}).filter(v=>/\.sldprt$/i.test(v)).map(n=>p.join(dir,n))
 .find(n=>createHash('sha256').update(fs.readFileSync(n)).digest('hex').startsWith('51065319'));
const raw=fs.readFileSync(f),all=P.streams(raw,codec),sha=createHash('sha256').update(raw).digest('hex');
const assert=require('node:assert/strict');
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
assert.equal(ix.version,10000);
const stream=8,name=ix.streams[stream].name.replace(/-ResolvedFeatures$/,'-Partition');
const b=all[ix.streams[stream].name];
const Y=new Map(),byStage=[];
function check(parsed,stage){
 const M=new Map(parsed.nodes.map(n=>[n.index,n])),hits=[];
 const hidden=new Set(parsed.hidden??[]),body=f=>M.get(f.values.shell||f.values.front_shell)?.values.body;
 const seen=new Set(),ids=new Map();
 let next=1;
 for(const n of M.values())if(n.values?.node_id>=next)next=n.values.node_id+1;
 for(const f of [...M.values()].filter(n=>n.type===14)
   .sort((a,b)=>Number(hidden.has(body(a)))-Number(hidden.has(body(b)))||a.index-b.index)){
  const k=f.values.node_id;
  ids.set(f.index,seen.has(k)?next++:k);seen.add(k);
 }
 for(const n of M.values()){
  if(n.type!==81||M.get(M.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=M.get(n.values.owner);
  if(f?.type!==14)continue;
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  if(v[0]!==55||v[1]!==43)continue;
  const key=v.join(','),attach=f.values.section_node_id??f.values.node_id;
  if(!Y.has(key))Y.set(key,{v,seen:[]});
  Y.get(key).seen.push([stage,f.index,attach,ids.get(f.index),body(f)]);
  hits.push(f.index);
 }
 if(hits.length)byStage.push([stage,hits.length]);
}
const S=P.sections(all[name],0).out;
for(const [i,s]of S.entries()){
 if(s.kind!=='partition')continue;
 const x=Buffer.from(s.body),model=XT.parse(x,true);
 check(model,i+':final');
 if(S[i+1]?.kind!=='deltas')continue;
 delta(Buffer.from(S[i+1].body),{bytes:x,parsed:model},XT,(g,live)=>check({...model,nodes:[...live.values()]},i+':'+g.id));
}
const start=24710,stop=27240,results=[];
const literal=Buffer.from('ffff010013006d6f46696c6c65745375726649645265705f63','hex');
const shape=new Map([[0x80d2,[83,48]],[0x82ef,[72,40]],[0x80cb,[null,40]]]);
const pair=new Map();
for(const N of Y.values()){
 const v=N.v,k=[v[5],v[6],v[8]].join(',');
 if(!pair.has(k))pair.set(k,[]);
 pair.get(k).push(N);
}
const key=a=>[b.readUInt32LE(a),b.readUInt32LE(a+4),b.readUInt32LE(a+8)];
for(let a=start;a+40<=stop;a++){
 if(b.readUInt32LE(a+4)!==43||b.readUInt32LE(a+8)!==1555265879||
    b.readUInt16LE(a)!==0x80cd||b.readUInt16LE(a+2)!==207)continue;
 const outer=b.readUInt16LE(a-4),context=b.readUInt16LE(a-2),child=b.readUInt16LE(a+12);
 const r={at:a-4,ownerAt:a,outer,context,child,seedAt:null,form:'unassigned'};
 if(context===728&&(outer===0x8203||outer===0x820b)){
  if(shape.has(child)&&b.readUInt16LE(a+14)===0&&b.readUInt16LE(a+16)===0x80cd&&b.readUInt16LE(a+18)===734){
   const [type,len]=shape.get(child);
   r.form='short';r.seedAt=a+20;r.seedType=type;r.end=r.at+len;
   assert(len===40?b.readUInt32LE(a+32)===0:b.readInt32LE(a+32)===-1&&b.readBigUInt64LE(a+36)===0n);
  }else if(b.subarray(a+12,a+12+literal.length).equals(literal)){
   const t=a+12+literal.length;
   assert(b.readUInt16LE(t+2)===0x80cd&&b.readUInt16LE(t+4)===734);
   r.form='literalFillet';r.seedAt=t+6;r.seedType=72;r.end=t+18;
  }
 }
 if(r.seedAt!==null){
  r.seed=key(r.seedAt);
  const good=pair.get(r.seed.join(','))??[];
  r.native=good.filter(x=>r.seedType===null||x.v[4]===r.seedType).map(x=>({type:x.v[4],states:x.seen}));
  r.shift=[-4,-2,2,4].map(d=>(pair.get(key(r.seedAt+d).join(','))??[]).length);
  r.keyPlusOne=(pair.get([r.seed[0],r.seed[1],r.seed[2]+1].join(','))??[]).length;
 }
 results.push(r);
}
const cache=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP887/checked-offset-line-wrappers.json')));
const cached=cache.states.map(s=>{
 const stage='0:'+s.state,prior=new Set(s.rows.map(x=>x.body+':'+x.face));
 const names=[...Y.values()].flatMap(x=>x.seen.filter(q=>q[0]===stage).map(q=>q[4]+':'+q[3]));
 const named=new Set(names);
 return {stage,compared:prior.size,names:names.length,namedFaces:named.size,
         matching:[...prior].filter(v=>named.has(v)).length,
         aliases:[...named].filter(v=>names.filter(x=>x===v).length>1).length};
});
assert(results.length&&byStage.length&&cached.every(x=>x.matching===x.compared));
console.log(JSON.stringify({file:sha,stream,code:ix.version,byStage,cached,nativeNames:[...Y.values()],archive:results},null,2));
