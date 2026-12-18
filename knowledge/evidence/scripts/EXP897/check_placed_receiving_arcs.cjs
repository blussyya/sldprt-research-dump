'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [root,maps,reader,poses,receiver]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs'),{alternate}=require('../EXP895/read_short_arc_backups.cjs');
const T=1e-9,cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]),dist=(a,b)=>Math.hypot(...sub(a,b));
const R0=[[1,0,0],[0,1,0],[0,0,1]],tr=M=>[0,1,2].map(i=>M.map(x=>x[i]));
const scope=JSON.parse(fs.readFileSync(poses)),sources=JSON.parse(fs.readFileSync(receiver)).rows;
const all=[];
function f64s(b,a,k){return Array.from({length:k},(_,i)=>b.readDoubleLE(a+8*i));}
function endMatch(E,M,U,V){
 const q=(E.v??[]).filter(Boolean).map(id=>M.vertices.get(id)?.p).filter(Boolean);
 return q.length===2&&(dist(q[0],U)<=T&&dist(q[1],V)<=T||dist(q[1],U)<=T&&dist(q[0],V)<=T);
}
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex'),W=scope.filter(w=>w.file===file&&w.poseGroups.length===1);
 if(!W.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 for(const i of new Set(W.map(w=>w.stream))){
  const k=map.streams[i].name,b=Buffer.from(S[k]),blocks=P.sections(S[k.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
  assert(alternate(raw,map,i).equals(b));
  const rows=[],counts={visited:0,topologyFails:0,buildFails:0,closureFails:0},H=new Map();
  for(const w of W.filter(x=>x.stream===i)){
   const [a,x,kind,id,flag]=w.poseGroups[0][0],t=f64s(b,x,3),M=flag?[0,1,2].map(j=>f64s(b,x-72+24*j,3)):R0;
   if(kind!=='LWDATA')assert(dist(M.map(v=>-dot(v,t)),f64s(b,a+2,3))<=1e-12);
   for(const o of w.arcOffsets){
    const C=sources.find(q=>q.arc===o&&q.file===file&&q.stream===i);
    assert(C?.fields?.length===3);
    const local=C.fields.map(([a])=>f64s(b,a,3)),radius=dist(local[0],local[2]);
    if(radius<=T||Math.abs(dist(local[1],local[2])-radius)>T)continue;
    const variants=[
     ['posed',M.map(r=>r[2]),local.map(v=>M.map(r=>dot(r,sub(v,t))))],
     ['oppositeSign',M.map(r=>r[2]),local.map(v=>M.map(r=>dot(r,v.map((q,j)=>q+t[j]))))],
     ['untransformed',[0,0,1],local],
     ['transposed',M[2],local.map(v=>tr(M).map(r=>dot(r,sub(v,t))))],
    ];
    const row={arc:o,poseAt:a,poseKind:kind,receiverSketch:C.receiverSketch,closed:dist(local[0],local[1])<=T,translationAt:x,matrixPresent:flag,
      matches:Object.fromEntries(variants.map(([k])=>[k,{states:0,trimStates:0,fullStates:0,maxMetres:0,first:null}]))};
    const d=Math.round(radius/T),v=H.get(d)??[];
    v.push({row,variants,radius});H.set(d,v);rows.push(row);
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
    if(c?.type!=='circle')continue;
    const d=Math.round(c.r/T);
    for(const a of [d-1,d,d+1])for(const q of H.get(a)??[]){
     if(Math.abs(c.r-q.radius)>T)continue;
     for(const [name,n,[u,v,w]]of q.variants){
      if(Math.abs(dot(n,c.n))<1-1e-12||dist(w,c.c)>T)continue;
      const plane=Math.max(Math.abs(dot(sub(u,c.c),c.n)),Math.abs(dot(sub(v,c.c),c.n)));
      if(plane>T)continue;
      const target=q.row.matches[name],record=found.get(target)??{trim:false,full:false,edges:[],maxMetres:0};
      record.maxMetres=Math.max(record.maxMetres,dist(w,c.c),Math.abs(c.r-q.radius),plane);
      const points=(E.v??[]).filter(Boolean).map(id=>M.vertices.get(id)?.p).filter(Boolean);
      record.trim||=!q.row.closed&&endMatch(E,M,u,v);
      record.full||=q.row.closed&&(points.length===0||points.length===2&&dist(points[0],points[1])<=T);
      record.edges.push(E.id);found.set(target,record);
     }
    }
   }
   for(const [k,x]of found){
    k.states++;k.trimStates+=x.trim;k.fullStates+=x.full;k.maxMetres=Math.max(k.maxMetres,x.maxMetres);
    if(!k.first||!k.first.trim&&!k.first.full&&(x.trim||x.full))k.first={state,...x};
   }
  }
  for(const [j,x]of blocks.entries()){
   if(!['partition','plain'].includes(x.kind))continue;
   const bytes=Buffer.from(x.body),q=XT.parse(bytes,true);
   visit('saved:'+j,q);
   if(blocks[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(blocks[j+1].body),{bytes,parsed:q},XT,(g,live)=>{
     if(!seen.has(g.id)){seen.add(g.id);visit(g.id,{...q,nodes:[...live.values()]});}
    });
    if(d.error||Object.keys(d.mismatch??{}).length)counts.closureFails++;
   }
  }
  all.push({file,stream:i,version:map.version,rows:rows.sort((a,b)=>a.arc-b.arc),counts});
 }
}
assert.equal(all.reduce((n,s)=>n+s.rows.length,0),scope.filter(x=>x.poseGroups.length===1).reduce((n,s)=>n+s.arcOffsets.length,0));
console.log(JSON.stringify(all.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,2));
