'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,maps,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},F=new Map(),R=[];
const hash=b=>createHash('sha256').update(b).digest('hex');
const matchGuid=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
for(const r of JSON.parse(fs.readFileSync(report)).rows){
 if(!r.guid)continue;
 if(!F.has(r.file))F.set(r.file,new Map());
 if(!F.get(r.file).has(r.stream))F.get(r.file).set(r.stream,[]);
 F.get(r.file).get(r.stream).push({...r,states:0,hits:[],copies:[],nativeGuidCount:0});
}
function join(nodes, rows, family,state){
 const N=new Map([...nodes].map(k=>[k.index,k])),B=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const def=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  const owner=N.get(n.values.owner);
  if(!def||!owner)continue;
  for(const k of n.values.fields){
   const q=N.get(k);
   if(q?.type!==84)continue;
   const a=q.values.values, strings=typeof a==='string'?[a]:Array.from(a??[]);
   for(const s of strings){
    if(typeof s!=='string'||!matchGuid.test(s))continue;
    const h=s.toLowerCase();
    if(!B.has(h))B.set(h,[]);
    B.get(h).push([family,state,def,owner.type,owner.index,owner.values.node_id??null]);
   }
  }
 }
 for(const r of rows){
  r.states++;
  r.nativeGuidCount+=B.size;
  if(B.has(r.guid))r.hits.push(...B.get(r.guid));
 }
}
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n))continue;
 const b=fs.readFileSync(p.join(root,n)),h=hash(b),W=F.get(h);
 if(!W)continue;
 F.delete(h);
 const S=P.streams(b,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 for(const [i,rows]of W){
  const r=m.streams.find(s=>s.id===i), stem=r.name.replace(/ResolvedFeatures$/,'');
  const peerKinds={GhostPartition:'ghost',Partition:'primary'};
  for(const [k,family]of Object.entries(peerKinds)){
   const x=S[stem+k]??(k==='Partition'&&/Config-0-$/.test(stem)?S.Partition:null);
   if(!x)continue;
   const blocks=P.sections(x,0,codec).out;
   for(const [j,s]of blocks.entries()){
    if(s.kind!=='partition')continue;
    const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
    if(parsed.error||topology(parsed).errors.length)continue;
    join(parsed.nodes,rows,family,[j,null]);
    const next=blocks[j+1];
    if(next?.kind==='deltas')delta(Buffer.from(next.body),{bytes,parsed},X,(g,L)=>{
     const nodes=[...L.values()];
     if(!topology({...parsed,nodes}).errors.length)join(nodes,rows,family,[j,g.id]);
    });
   }
  }
  for(const q of rows){
   const U=[Buffer.from(q.guid,'utf16le'),Buffer.from(q.guid.toUpperCase(),'utf16le')];
   const seen=new Set();
   for(const s of m.streams)if(s.id!==i&&S[s.name]){
    const data=Buffer.from(S[s.name]);
    for(const b of U){
     const t=data.indexOf(b);
     if(t>=0&&!seen.has(s.id)) {seen.add(s.id);q.copies.push([s.id,s.type,t]);}
    }
   }
   q.token=hash(q.guid);
   delete q.guid;
  }
  R.push(...rows);
 }
}
if(F.size)throw Error('missing expected files');
console.log(JSON.stringify(R.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.box-b.box),null,1));
