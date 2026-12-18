'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,input]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(fs.readFileSync(input));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dot=(a,b)=>a.reduce((n,v,j)=>n+v*b[j],0),sub=(a,b)=>a.map((v,j)=>v-b[j]),norm=a=>Math.hypot(...a);
const scale=(a,k)=>a.map(v=>v*k),add=(a,b)=>a.map((v,i)=>v+b[i]);
const onAxis=(v,a)=>norm(sub(v,scale(a,dot(v,a))));
const work=new Map(),seen=new Set();
for(const q of K.candidates){
 if(!work.has(q.file))work.set(q.file,[]);
 const d=sub(q.world[1],q.world[0]);
 work.get(q.file).push({...q,O:q.world[0],U:scale(d,1/norm(d))});
}
let nativeCount=0;
function atomOwners(V){
 const N=new Map(V.nodes.map(q=>[q.index,q])),a=new Map(),m=new Map();
 for(const q of V.nodes){
  if(q.type!==81)continue;
  const k=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(k!=='ATOM_ID_2001'&&k!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const w=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(w.length===1)(k==='ATOM_ID_2001'?a:m).set(q.values.owner,w[0]);
 }
 return [a,m];
}
function inspect(cases,V,state,status){
 status.states++;
 if(topology(V).errors.length){status.unsupported++;return;}
 let M;
 try{M=build(V);}catch(e){status.unsupported++;return;}
 status.analytic++;
 const W=[];
 for(const f of M.faces){
  if(f.surface.type!=='cylinder')continue;
  const ids=new Set(f.loops.flatMap(L=>L.coedges.map(c=>c.edge)));
  const rings=[...ids].map(i=>M.edges.get(i)).filter(e=>e.curve.type==='circle');
  W.push([f,rings]);
 }
 if(!W.length)return;
 const [a,m]=atomOwners(V);
 for(const q of cases){
  function hit(O,r,record){
   for(const [f,rings] of W){
    const S=f.surface;
    if(Math.abs(S.r-r)>T||Math.abs(Math.abs(dot(q.U,S.a))-1)>A||onAxis(sub(S.p,O),q.U)>T)continue;
    if(record)q.supportStates.add(state);
    const first=rings.filter(e=>Math.abs(e.curve.r-r)<=T&&norm(sub(e.curve.c,O))<=T&&
                              Math.abs(Math.abs(dot(q.U,e.curve.n))-1)<=A);
    if(!first.length)continue;
    if(!record)return true;
    const end=rings.filter(e=>Math.abs(e.curve.r-r)<=T&&onAxis(sub(e.curve.c,O),q.U)<=T&&
                           Math.abs(Math.abs(dot(q.U,e.curve.n))-1)<=A);
    const bounds=end.map(e=>[e.id,dot(sub(e.curve.c,O),q.U)]).sort((a,b)=>a[1]-b[1]);
    const bestError=Math.max(onAxis(sub(S.p,O),q.U),Math.abs(S.r-r),
                             ...first.map(e=>norm(sub(e.curve.c,O))));
    const signature=[f.id,a.get(f.body),m.get(f.body),first.map(e=>e.id).sort((x,y)=>x-y),bounds];
    const key=JSON.stringify(signature);
    const prev=q.matches[key]??={key:signature,states:[],metres:bestError};
    prev.states.push(state);
    prev.metres=Math.max(prev.metres,bestError);
   }
   return false;
  }
  hit(q.O,q.radius,true);
  if(hit(add(q.O,scale(q.normal,1e-6)),q.radius,false))q.shiftedAxis++;
  if(hit(q.O,q.radius+1e-6,false))q.shiftedRadius++;
 }
}
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 if(!fs.existsSync(dir))continue;
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex');
  if(!work.has(h)||seen.has(h))continue;
  seen.add(h);
  const Q=work.get(h), F=P.streams(bytes),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const stream of new Set(Q.map(v=>v.stream))){
   const S=map.streams[stream],cases=Q.filter(v=>v.stream===stream),status={states:0,analytic:0,unsupported:0,parsed:0,replayErrors:0};
   const key=S.name.replace(/-ResolvedFeatures$/,'-Partition');
   for(const q of cases)Object.assign(q,{matches:{},supportStates:new Set(),shiftedAxis:0,shiftedRadius:0});
   try{
    const chunks=P.sections(F[key],0);
    if(chunks.error)throw Error('envelope');
    for(const [i,s] of chunks.out.entries()){
     if(s.kind!=='partition')continue;
     const raw=Buffer.from(s.body),parsed=X.parse(raw,true);
     if(parsed.error)continue;
     status.parsed++;
     inspect(cases,parsed,'final:'+i,status);
     const n=chunks.out[i+1];if(n?.kind!=='deltas')continue;
     const q=delta(Buffer.from(n.body),{bytes:raw,parsed},X,(g,live)=>inspect(cases,{...parsed,nodes:[...live.values()]},g.id,status));
     if(q.error||Object.keys(q.mismatch??{}).length)status.replayErrors++;
    }
   }catch(e){status.error=e.message;}
   nativeCount+=status.analytic;
   for(const q of cases){
    const result={file:h,save:q.save,stream,frame:q.offset,axis:q.axis,sketchStart:q.sketchStart,
      radius:q.radius,length:q.length,slots:q.slots,keys:q.keys,indexed:q.indexed,sketchId:q.sketchId,status,matching:Object.values(q.matches),supportStates:[...q.supportStates],
      controls:[q.shiftedAxis,q.shiftedRadius]};
    console.log(JSON.stringify(result));
   }
  }
 }
}
if(seen.size!==work.size)throw Error('missing '+(work.size-seen.size)+' parts');
console.error(JSON.stringify({parts:seen.size,nativeCount}));
