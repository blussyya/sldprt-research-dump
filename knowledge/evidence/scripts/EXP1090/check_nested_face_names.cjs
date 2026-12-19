'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(s=>p.resolve(s));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codecs={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const pending=new Map(),results=[],shifts=[-4,-2,2,4];
const profile=JSON.parse(fs.readFileSync(report));
for(const row of profile.rows){
 if(!pending.has(row.file))pending.set(row.file,new Map());
 const streams=pending.get(row.file);
 if(!streams.has(row.stream))streams.set(row.stream,[]);
 streams.get(row.stream).push({...row,states:0,ownerStates:0,exact:[],shiftMatches:[0,0,0,0],
                               keyPlusOne:0,ordinalPlusOne:0,ordinalMinusOne:0});
}

function faceNames(model){
 const M=new Map(model.nodes.map(n=>[n.index,n])),by=new Map();
 for(const n of M.values()){
  if(n.type!==81||M.get(M.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=M.get(n.values.owner);
  if(f?.type!==14)continue;
  const v=n.values.fields.flatMap(i=>M.get(i)?.type===82?Array.from(M.get(i).values.values):[]);
  if(v.length<9||(v[0]!==54&&v[0]!==65))continue;
  const key=v[0]+':'+v[1]+':'+(v[2]>>>0);
  if(!by.has(key))by.set(key,[]);
  by.get(key).push([f.values.node_id??f.index,v,f.index]);
 }
 return by;
}
const equal=(v,start,items)=>start.every((off,i)=>(v[off]>>>0)===items[i]);
function compare(model,Q,stage){
 const by=faceNames(model);
 for(const r of Q){
  r.states++;
  const curve=r.family==='CrvPattern',type=curve?54:65;
  const candidates=by.get(type+':'+r.owner+':'+r.ownerSecond);
  if(!candidates)continue;
  r.ownerStates++;
  const at=curve?[7,8,10]:[5,6,8],found=[];
  for(const [id,v,ptr]of candidates){
   const ordinal=curve?v[4]:null, sameOrdinal=!curve||r.ordinal===ordinal;
   if(equal(v,at,r.seed)){
    if(sameOrdinal)found.push({id,ptr,childType:v[curve?6:4],sameTail:
      curve?(v[11]>>>0)===r.tail[0]&&(v[12]>>>0)===r.tail[1]:null});
    r.ordinalPlusOne+=curve&&ordinal===r.ordinal+1;
    r.ordinalMinusOne+=curve&&ordinal===r.ordinal-1;
   }
   if(sameOrdinal&&equal(v,at,[r.seed[0],r.seed[1],r.seed[2]+1]))r.keyPlusOne++;
   for(const [j,tuple]of r.shifted.entries())if(sameOrdinal&&equal(v,at,tuple))r.shiftMatches[j]++;
  }
  if(found.length)r.exact.push([stage,found]);
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),key=createHash('sha256').update(raw).digest('hex');
 if(!pending.has(key))continue;
 const Q=pending.get(key);pending.delete(key);
 const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,key+'.json.gz')))),all=P.streams(raw,codecs);
 for(const [id,rows]of Q){
  const s=ix.streams.find(x=>x.id===id);
  if(!s?.name.endsWith('ResolvedFeatures'))throw Error('stream scope');
  const source=all[s.name],native=all[s.name.replace(/-ResolvedFeatures$/,'-Partition')];
  for(const r of rows)r.shifted=shifts.map(j=>[0,4,8].map(k=>source.readUInt32LE(r.start+24+j+k)));
  const sections=native?P.sections(native,0,codecs).out:[];
  let errors=0;
  for(const [j,part]of sections.entries()){
   if(part.kind!=='partition')continue;
   const bytes=Buffer.from(part.body),parsed=XT.parse(bytes,true);
   if(parsed.error){errors++;continue;}
   compare(parsed,rows,[j,null]);
   if(sections[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>
      compare({nodes:[...live.values()]},rows,[j,g.id]));
    errors+=Boolean(d.error);
   }
  }
  for(const r of rows){
   const faces=new Set(),types=new Set();
   let exactStates=0,multipleFaces=0,tailStates=0;
   for(const [,holds]of r.exact){
    exactStates++;
    multipleFaces+=new Set(holds.map(h=>h.ptr)).size>1;
    tailStates+=holds.some(h=>h.sameTail);
    for(const h of holds){faces.add(h.id);types.add(h.childType);}
   }
   results.push({file:r.file,stream:id,code:r.code,start:r.start,family:r.family,outer:r.outer,child:r.child,
                 ordinal:r.family==='CrvPattern'?r.ordinal:null, states:r.states,ownerStates:r.ownerStates,
                 matchedStates:exactStates, statesWithMultipleNativeFaces:multipleFaces,tailStates,errors,
                 nativeIds:[...faces].sort((a,b)=>a-b),nativeChildTypes:[...types].sort((a,b)=>a-b),
                 shiftMatches:r.shiftMatches,keyPlusOne:r.keyPlusOne,ordinalPlusOne:r.ordinalPlusOne,ordinalMinusOne:r.ordinalMinusOne});
  }
 }
}
if(pending.size)throw Error('missing files');
results.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.start-b.start);
console.log(JSON.stringify({profileCount:profile.profiles.length,shifts,rows:results},null,1));
