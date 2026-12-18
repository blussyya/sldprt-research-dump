'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(n=>p.resolve(n));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {dot,cross,norm,sub}=G;
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const Z=JSON.parse(fs.readFileSync(args));
const W=new Map();
for(const q of Z){if(!W.has(q.file))W.set(q.file,[]);W.get(q.file).push(q);}
const T=1e-9,A=1e-11,R=[];
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n))continue;
 const bytes=fs.readFileSync(p.join(root,n)),file=createHash('sha256').update(bytes).digest('hex');
 if(!W.has(file))continue;
 const Q=W.get(file);W.delete(file);
 const S=P.streams(bytes,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz'))));
 for(const r of Q){
  const key=m.streams[r.stream].name,value=r.typedDepthMetres,owner=r.owner;
  const q={...r,states:0,near:[],wrongDepth:0,wrongOwner:0};
  R.push(q);
  const blocks=P.sections(S[key.replace(/ResolvedFeatures$/,'Partition')],0).out;
  function inspect(x,stage){
   q.states++;
   const M=build(x),N=new Map(x.nodes.map(n=>[n.index,n])),names=new Map();
   for(const n of x.nodes){
    if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
    const d=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
    const face=N.get(n.values.owner);if(face?.type===14)names.set(face.values.node_id,d);
   }
   const F=M.faces.filter(f=>f.surface.type==='plane');
   const hits=[];
   for(const f of F){
    const label=names.get(f.id);
    if(label?.[0]!==40||label[4]!==1)continue;
    for(const g of F){
     const other=names.get(g.id);
     if(f===g||f.body!==g.body||norm(cross(f.surface.n,g.surface.n))>A||other?.[0]!==40)continue;
     const d=Math.abs(dot(f.surface.n,sub(f.surface.p,g.surface.p)));
     const baseOwner=8,baseKey=owner===8?0:1;
     if(other[1]!==baseOwner||other[4]!==baseKey)continue;
     if(label[1]===owner){
      if(Math.abs(d-value)<=T)hits.push({faces:[f.id,g.id],metres:d,farCap:label.slice(0,5),baseCap:other.slice(0,5)});
      if(Math.abs(d-value-1e-6)<=T)q.wrongDepth++;
     }
     if(label[1]===owner+1&&Math.abs(d-value)<=T)q.wrongOwner++;
    }
   }
   if(hits.length)q.near.push({stage,hits});
  }
  for(const [i,s]of blocks.entries()){
   if(s.kind!=='partition')continue;
   const raw=Buffer.from(s.body),x=XT.parse(raw,true);
   inspect(x,i+':head');
   if(blocks[i+1]?.kind==='deltas')delta(Buffer.from(blocks[i+1].body),{bytes:raw,parsed:x},XT,(g,L)=>inspect({...x,nodes:[...L.values()]},i+':'+g.id));
  }
 }
}
console.log(JSON.stringify(R,null,1));
