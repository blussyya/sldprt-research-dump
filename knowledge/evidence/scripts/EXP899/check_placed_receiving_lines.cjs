'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,poses,receiver]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {alternate}=require('../EXP895/read_short_arc_backups.cjs');
const T=1e-9,Q=2*T;
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]),dist=(a,b)=>Math.hypot(...sub(a,b));
const I=[[1,0,0],[0,1,0],[0,0,1]],tr=M=>[0,1,2].map(i=>M.map(x=>x[i]));
const scope=JSON.parse(fs.readFileSync(poses)),sources=JSON.parse(receiver.endsWith('.xz')?execFileSync('xz',['-dc',receiver],{maxBuffer:8*1024*1024}):fs.readFileSync(receiver)).rows;
const all=[];
const f64s=(b,a,k)=>Array.from({length:k},(_,i)=>b.readDoubleLE(a+8*i));
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
 const W=scope.filter(w=>w.file===file&&w.poseGroups.length===1);
 if(!W.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 for(const i of new Set(W.map(w=>w.stream))){
  const k=map.streams[i].name,b=Buffer.from(S[k]),native=S[k.replace(/-ResolvedFeatures$/,'-Partition')];
  assert(alternate(raw,map,i).equals(b));
  assert(native);
  const blocks=P.sections(native,0).out,rows=[],H=new Map(),counts={visited:0,topologyFails:0,buildFails:0,closureFails:0};
  for(const w of W.filter(x=>x.stream===i)){
   const [a,x,kind,id,flag]=w.poseGroups[0][0],t=f64s(b,x,3),M=flag?[0,1,2].map(j=>f64s(b,x-72+24*j,3)):I;
   if(kind!=='LWDATA')assert(dist(M.map(v=>-dot(v,t)),f64s(b,a+2,3))<=1e-12);
   for(const o of w.arcOffsets){
    const c=sources.find(q=>q.arc===o&&q.file===file&&q.stream===i);
    assert.equal(c.fields.length,2);
    const local=c.fields.map(([a])=>f64s(b,a,3)),L=dist(local[0],local[1]);
    const variants=[
     ['posed',local.map(v=>M.map(r=>dot(r,sub(v,t))))],
     ['oppositeSign',local.map(v=>M.map(r=>dot(r,v.map((q,j)=>q+t[j]))))],
     ['untransformed',local],
     ['transposed',local.map(v=>tr(M).map(r=>dot(r,sub(v,t))))],
    ];
    const row={archiveRecordId:o,
     matches:Object.fromEntries(variants.map(([k])=>[k,{states:0,uniqueStates:0,tiedStates:0,equalPositionStates:0,firstState:null,firstUniqueEdge:null}]))};
    const d=Math.round(L/Q),v=H.get(d)??[];
    v.push({row,variants,L});H.set(d,v);rows.push(row);
   }
  }
  const seen=new Set();
  function visit(state,parsed){
   if(parsed.error||!parsed.nodes.some(x=>x.type===12))return;
   if(topology(parsed).errors.length){counts.topologyFails++;return;}
   let M;try{M=build(parsed);}catch{counts.buildFails++;return;}
   counts.visited++;
   const found=new Map();
   for(const E of M.edges.values()){
    let c=E.curve;while(c?.type==='trimmed')c=c.basis;
    if(c?.type!=='line')continue;
    const v=(E.v??[]).map(id=>M.vertices.get(id)?.p).filter(Boolean);
    if(v.length!==2)continue;
    const [a,b]=v,L=dist(a,b),key=Math.round(L/Q);
    if(!L)continue;
    for(const j of [key-1,key,key+1])for(const q of H.get(j)??[]){
     if(Math.abs(q.L-L)>Q)continue;
     for(const [name,[u,v]]of q.variants){
      const e=Math.min(Math.max(dist(a,u),dist(b,v)),Math.max(dist(a,v),dist(b,u)));
      if(e>T)continue;
      const target=q.row.matches[name],hits=found.get(target)??new Map();
      hits.set(E.id,e===0);found.set(target,hits);
     }
    }
   }
   for(const [k,x]of found){
    k.states++;k.uniqueStates+=x.size===1;k.tiedStates+=x.size!==1;
    k.equalPositionStates+=[...x.values()].some(Boolean);
    if(k.firstState===null)k.firstState=state;
    if(k.firstUniqueEdge===null&&x.size===1)k.firstUniqueEdge=[...x.keys()][0];
   }
  }
  for(const [j,x]of blocks.entries()){
   if(!['partition','plain'].includes(x.kind))continue;
   const bytes=Buffer.from(x.body),q=XT.parse(bytes,true);visit('saved:'+j,q);
   if(blocks[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(blocks[j+1].body),{bytes,parsed:q},XT,(g,live)=>{
     if(!seen.has(g.id)){seen.add(g.id);visit(g.id,{...q,nodes:[...live.values()]});}
    });
    if(d.error||Object.keys(d.mismatch??{}).length)counts.closureFails++;
   }
  }
  all.push({file,stream:i,version:map.version,rows:rows.sort((a,b)=>a.archiveRecordId-b.archiveRecordId),counts});
 }
}
assert.equal(all.reduce((n,s)=>n+s.rows.length,0),scope.filter(x=>x.poseGroups.length===1).reduce((n,s)=>n+s.arcOffsets.length,0));
console.log(JSON.stringify(all.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,2));
