'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,poses,receiver]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {alternate}=require('../EXP895/read_short_arc_backups.cjs');
const T=1e-9,I=[[1,0,0],[0,1,0],[0,0,1]];
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]),dist=(a,b)=>Math.hypot(...sub(a,b));
const tr=M=>[0,1,2].map(i=>M.map(x=>x[i])),v3=(b,a)=>[0,8,16].map(i=>b.readDoubleLE(a+i));
const key=x=>x.map(v=>Math.floor(v/T));
const named=['posed','oppositeSign','untransformed','transposed'];
const scope=JSON.parse(fs.readFileSync(poses)),sources=JSON.parse(receiver.endsWith('.xz')?execFileSync('xz',['-dc',receiver],{maxBuffer:8*1024*1024}):fs.readFileSync(receiver)).rows,result=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
 const W=scope.filter(w=>w.file===file&&w.poseGroups.length===1);if(!W.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 for(const i of new Set(W.map(w=>w.stream))){
  const k=map.streams[i].name,b=Buffer.from(S[k]),native=S[k.replace(/-ResolvedFeatures$/,'-Partition')];
  assert(alternate(raw,map,i).equals(b));
  assert(native);
  const blocks=P.sections(native,0).out,rows=[],H=new Map(),counts={visited:0,topologyFails:0,buildFails:0,closureFails:0};
  for(const w of W.filter(x=>x.stream===i)){
   const [a,x,kind,id,flag]=w.poseGroups[0][0],t=v3(b,x),M=flag?[0,1,2].map(j=>v3(b,x-72+24*j)):I;
   if(kind!=='LWDATA')assert(dist(M.map(v=>-dot(v,t)),v3(b,a+2))<=1e-12);
   for(const record of w.arcOffsets){
    const C=sources.find(q=>q.archiveRecordId===record&&q.file===file&&q.stream===i),p0=v3(b,C.coordinateAt);
    const v=[M.map(r=>dot(r,sub(p0,t))), M.map(r=>dot(r,p0.map((q,j)=>q+t[j]))), p0,
      tr(M).map(r=>dot(r,sub(p0,t)))];
    const row={archiveRecordId:record,matches:Object.fromEntries(named.map(k=>[k,{states:0,uniqueStates:0,tiedStates:0,firstState:null,firstUniqueVertex:null}]))};
    rows.push(row);
    for(const [j,X]of v.entries()){
     const q=key(X).join(':'),L=H.get(q)??[];
     L.push({X,target:row.matches[named[j]]});H.set(q,L);
    }
   }
  }
  const seen=new Set();
  function visit(state,parsed){
   if(parsed.error||!parsed.nodes.some(x=>x.type===12))return;
   if(topology(parsed).errors.length){counts.topologyFails++;return;}
   let M;try{M=build(parsed);}catch{counts.buildFails++;return;}
   counts.visited++;
   const found=new Map();
   for(const v of M.vertices.values()){
    const [i,j,k]=key(v.p);
    for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++)for(let c=-1;c<=1;c++)for(const q of H.get([i+a,j+b,k+c].join(':'))??[]){
     if(!(dist(v.p,q.X)<=T))continue;
     const hit=found.get(q.target)??new Set();hit.add(v.id);found.set(q.target,hit);
    }
   }
   for(const [r,hit]of found){
    r.states++;r.uniqueStates+=hit.size===1;r.tiedStates+=hit.size>1;
    if(r.firstState===null)r.firstState=state;
    if(r.firstUniqueVertex===null&&hit.size===1)r.firstUniqueVertex=[...hit][0];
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
  result.push({file,stream:i,version:map.version,rows:rows.sort((a,b)=>a.archiveRecordId-b.archiveRecordId),counts});
 }
}
assert.equal(result.reduce((n,r)=>n+r.rows.length,0),scope.filter(q=>q.poseGroups.length===1).reduce((n,q)=>n+q.arcOffsets.length,0));
console.log(JSON.stringify(result.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,2));
