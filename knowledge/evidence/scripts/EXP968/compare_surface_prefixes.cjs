'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [root,maps,reader,report]=process.argv.slice(2).map(s=>p.resolve(s));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const W=new Map(),out=[];
for(const q of JSON.parse(fs.readFileSync(report))){
 if(!W.has(q.file))W.set(q.file,[]);
 q.read={states:0,errors:[],offsets:{}};
 q.repeatKeys=q.repeats.map(([at,key])=>({at,key,states:0,faces:new Set()}));
 W.get(q.file).push(q);
}
function collect(model){
 const M=new Map(model.nodes.map(n=>[n.index,n])),faces=[];
 for(const n of M.values()){
  if(n.type!==81||M.get(M.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const face=M.get(n.values.owner);
  if(face?.type!==14)continue;
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  if(v.length>=5)faces.push([face.index,v]);
 }
 return faces;
}
function compare(model,queries){
 const V=collect(model);
 for(const q of queries){
  const mirror=q.kind==='moMirPatternSurfIdRep_c',want=mirror?59:72;
  q.read.states++;
  for(const [shift,owner,seed,key] of q.shapes){
   const a=V.filter(([,v])=>v[0]===want&&v[1]===owner[2]&&v[2]===owner[3]&&
                            (!seed||(v[5]===seed[2]&&v[6]===seed[3])));
   if(!a.length)continue;
   const R=q.read.offsets[shift]??={states:0,rows:0,slotMatches:[0,0,0],nextKey:0,keyStates:0,
                                   uniqueKeyStates:0,keyFaces:new Set(),types:{}};
   const k=mirror?8:4;
   R.states++;R.rows+=a.length;
   const hit=a.filter(([,v])=>v[k]===key);
   R.keyStates+=hit.length>0;
   R.uniqueKeyStates+=hit.length===1;
   for(const [face]of hit)R.keyFaces.add(face);
   for(const [,v]of a){
    for(let j=-1;j<=1;j++)R.slotMatches[j+1]+=v[k+j]===key;
    R.nextKey+=v[k]===key+1;
    const kind=mirror?v[4]:v[0],t=R.types[kind]??=[0,0];
    t[0]++;t[1]+=v[k]===key;
   }
   if(shift!==0)continue;
   for(const r of q.repeatKeys){
    const match=a.filter(([,v])=>v[k]===r.key);
    r.states+=match.length>0;
    for(const [face]of match)r.faces.add(face);
   }
  }
 }
}
for(const group of ['new','online','original']){
 const dir=p.join(root,'test files '+group);
 if(!fs.existsSync(dir))continue;
 for(const n of fs.readdirSync(dir,{recursive:true})){
  if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,n)),h=createHash('sha256').update(raw).digest('hex'),rows=W.get(h);
  if(!rows)continue;
  W.delete(h);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),all=P.streams(raw),by=new Map();
  for(const q of rows){
   if(!by.has(q.stream))by.set(q.stream,[]);
   by.get(q.stream).push(q);
  }
  for(const [i,Q]of by){
   const name=ix.streams[i].name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!all[name]){for(const q of Q)q.read.errors.push('missing partition');continue;}
   const S=P.sections(all[name],0).out;
   for(const [j,s]of S.entries()){
    if(s.kind!=='partition')continue;
    const b=Buffer.from(s.body),model=XT.parse(b,true);
    if(model.error){for(const q of Q)q.read.errors.push('partition');continue;}
    compare(model,Q);
    if(S[j+1]?.kind!=='deltas')continue;
    const k=delta(Buffer.from(S[j+1].body),{bytes:b,parsed:model},XT,(g,live)=>{
     compare({...model,nodes:[...live.values()]},Q);
    });
    if(k.error)for(const q of Q)q.read.errors.push('delta');
   }
  }
  for(const q of rows){
   for(const r of Object.values(q.read.offsets))r.keyFaces=[...r.keyFaces].sort((a,b)=>a-b);
   for(const r of q.repeatKeys)r.faces=[...r.faces].sort((a,b)=>a-b);
   out.push(q);
  }
 }
}
assert(!W.size);
out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.declaration-b.declaration);
console.log(JSON.stringify(out,null,2));
