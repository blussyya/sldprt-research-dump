'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const wanted=new Map(),rows=[],counts={};
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const dist=(p,q)=>Math.hypot(...p.map((x,i)=>x-q[i]));
for(const q of JSON.parse(fs.readFileSync(proof,'utf8'))){
  if(q.feature!==149)continue;
  if(!wanted.has(q.h))wanted.set(q.h,[]);
  wanted.get(q.h).push(q);
}
function metadata(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),owners=new Set(),faces=new Set();
 for(const s of nodes){
  if(s.type!==81)continue;
  const name=N.get(N.get(s.values.definition)?.values.identifier)?.values.string;
  if(name==='LAST_BODY_MODIFYING_FEATURE_ID'){
    const fields=s.values.fields.flatMap(i=>N.get(i)?.type===82?[...N.get(i).values.values]:[]);
    if(fields[0]===161)owners.add(s.values.owner);
  }
  if(name==='FACE_ID_2001'){
    const v=N.get(s.values.fields[2])?.values.values;
    const face=N.get(s.values.owner);
    if(v?.[1]===161&&face?.type===14)faces.add(face.values.section_node_id??face.values.node_id);
  }
 }
 return [owners,faces];
}
function compare(parsed,row,arc,state){
 const [owners,faces]=metadata(parsed.nodes);
 if(!owners.size)return;
 row.states++;
 const M=build(parsed),B=M.faces.filter(f=>owners.has(f.body)&&faces.has(f.displayId)&&f.surface.type==='plane');
 const found=new Map();
 for(const f of M.faces)if(owners.has(f.body)&&faces.has(f.displayId)&&f.surface.type==='cylinder'&&Math.abs(f.surface.r-arc.radius)<=1e-9)row.cylinderSupport.push([state,f.id]);
 for(const f of B)for(const l of f.loops)for(const c of l.coedges){
  const e=M.edges.get(c.edge);let g=e.curve;
  while(g.type==='trimmed')g=g.basis;
  if(g.type!=='circle'||e.v?.length!==2||e.v.includes(null))continue;
  const [p,q]=e.v.map(i=>M.vertices.get(i).p);
  found.set(e.id,[g.r,dist(p,q)]);
 }
 for(const [id,[r,d]]of found){
   const radius=Math.abs(r-arc.radius),chord=Math.abs(d-arc.chord);
   if(radius<=1e-9)row.radiusMatches.push([state,id,radius,chord]);
   if(Math.max(radius,chord)<=1e-9)row.matches.push([state,id,radius,chord]);
   if(Math.max(Math.abs(r-(arc.radius+1e-6)),chord)<=1e-9)row.shifted++;
 }
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex');
 if(!wanted.has(h.slice(0,8)))continue;
 const targets=wanted.get(h.slice(0,8));wanted.delete(h.slice(0,8));
 const IX=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz'))));
 const S=P.streams(raw);
 for(const q of targets){
  const row=dict(q);
  const opts=q.arrays.flatMap(a=>a.choices);
  if(opts.length!==1||opts[0][0]!=='arc')throw Error('unexpected choice');
  const [type,index,pn,id,[u,v],o]=opts[0];
  if(pn!==q.firstKey||id===q.firstKey)throw Error('arc is not selected by the first column alone');
  const arc={radius:dist(u,o),chord:dist(u,v)};
  if(Math.abs(dist(v,o)-arc.radius)>1e-9)throw Error('inconsistent sketch radius');
  const name=IX.streams.find(s=>s.id===q.i).name.replace(/-ResolvedFeatures$/,'-Partition');
  const bytes=S[name];
  if(!bytes){bump('missingPartition');continue;}
  const P0=P.sections(bytes,0).out;
  for(const [i,s]of P0.entries()){
   if(s.kind!=='partition')continue;
   const primary=XT.parse(s.body,true);
   if(primary.error){bump('invalidNative');continue;}
   compare(primary,row,arc,'head:'+i);
   const k=P0[i+1];
   if(k?.kind!=='deltas')continue;
   const tmp={states:0,matches:[],radiusMatches:[],cylinderSupport:[],shifted:0};
   const ver=delta(Buffer.from(k.body),{bytes:Buffer.from(s.body),parsed:primary},XT,(g,live)=>{
    compare({...primary,nodes:[...live.values()]},tmp,arc,'saved:'+String(g.id));
   });
   if(ver.error||Object.keys(ver.mismatch??{}).length){bump('invalidReplay');continue;}
   row.states+=tmp.states;row.matches.push(...tmp.matches);row.radiusMatches.push(...tmp.radiusMatches);row.cylinderSupport.push(...tmp.cylinderSupport);row.shifted+=tmp.shifted;
  }
  bump('rows');
  bump('withOwner',+(row.states>0));
  bump('exactRadiusAndChord',+(row.matches.length>0));
  bump('shiftedMatched',+!!row.shifted);
  rows.push(row);
 }
}
function dict(q){return {file:q.h,stream:q.i,feature:149,next:161,at:q.start,key:q.firstKey,states:0,matches:[],radiusMatches:[],cylinderSupport:[],shifted:0};}
if(wanted.size)throw Error('missing parts');
console.log(JSON.stringify({counts,rows},null,1));
