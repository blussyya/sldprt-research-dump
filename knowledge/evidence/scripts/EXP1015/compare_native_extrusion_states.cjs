'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(n=>p.resolve(n));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const Q=JSON.parse(fs.readFileSync(args)),W=new Map();
for(const q of Q){if(!W.has(q.file))W.set(q.file,[]);W.get(q.file).push(q);}
const R=[];
for(const fn of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(fn))continue;
 const raw=fs.readFileSync(p.join(root,fn)),hash=createHash('sha256').update(raw).digest('hex');
 if(!W.has(hash))continue;
 const cfg=W.get(hash);W.delete(hash);
 const A=P.streams(raw,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
 for(const q of cfg){
  const key=m.streams[q.stream].name.replace(/ResolvedFeatures$/,'Partition'),blocks=P.sections(A[key],0).out;
  const states=[],owners=new Map();
  function inspect(x,label){
   states.push(label);
   const N=new Map(x.nodes.map(n=>[n.index,n]));
   for(const n of x.nodes){
    if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
    const d=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    if(!d[1]||N.get(n.values.owner)?.type!==14)continue;
    if(!owners.has(d[1]))owners.set(d[1],new Map());
    const J=owners.get(d[1]),F=J.get(label)??new Set();
    F.add(d[0]);
    J.set(label,F);
   }
  }
  for(const [i,s]of blocks.entries()){
   if(s.kind!=='partition')continue;
   const raw=Buffer.from(s.body),x=XT.parse(raw,true);
   if(x.error)continue;
   inspect(x,i+':head');
   if(blocks[i+1]?.kind==='deltas')delta(Buffer.from(blocks[i+1].body),{bytes:raw,parsed:x},XT,(g,L)=>inspect({...x,nodes:[...L.values()]},i+':'+g.id));
  }
  R.push({file:q.file,code:q.code,stream:q.stream,nativeStates:states.length,rows:q.rows.map(r=>{
   const choices=owners.get(r.id)??new Map();
   return {...r,ownerStates:choices.size,heads:[...choices.keys()].filter(x=>x.endsWith('head')).length,
           types:[...new Set([...choices.values()].flatMap(x=>[...x]))].sort((a,b)=>a-b)};
  })});
 }
}
console.log(JSON.stringify(R,null,1));
