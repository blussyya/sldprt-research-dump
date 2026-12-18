'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,input,reader,signedPath]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,W=new Map(),out=[],counts={},seen=new Set();
const add=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), sub=(a,b)=>a.map((x,j)=>x-b[j]);
for(const row of JSON.parse(fs.readFileSync(input,'utf8')).rows){
  if(!W.has(row[0]))W.set(row[0],[]);
  W.get(row[0]).push(row);
}
function replay(all,name){
 const conf=name.replace(/-ResolvedFeatures$/,'-Partition');
 if(!all[conf])return [];
 const parts=sections(all[conf],0).out,result=[];
 for(const [j,s] of parts.entries()){
  if(s.kind!=='partition')continue;
  const base={bytes:Buffer.from(s.body),parsed:xt.parse(s.body,true)};
  if(base.parsed.error)continue;
  function read(stage,nodes){
   if(!nodes.some(x=>x.type===12)||topology({...base.parsed,nodes}).errors.length)return;
   const refs=new Map(nodes.map(x=>[x.index,x]));
   const vertices=nodes.filter(x=>x.type===18&&x.values.point).map(x=>[x.index,x.values.node_id,x.values.owner,refs.get(x.values.point)?.values?.pvec]);
   if(vertices.some(x=>!Array.isArray(x[3])))throw Error('missing vertex point');
   result.push([stage===null?'final':stage.header[4]?'fork':'main',stage?.id??null,vertices,nodes,base.parsed]);
  }
  read(null,base.parsed.nodes);
  const step=parts[j+1];
  if(step?.kind==='deltas'){
   const q=delta(Buffer.from(step.body),base,xt,(stage,live)=>read(stage,[...live.values()]));
   if(q.error||Object.keys(q.mismatch??{}).length)return [];
  }
 }
 return result;
}




function incident(nodes,body,vertex){
 const N=new Map(nodes.map(x=>[x.index,x])), out=[];
 if(N.get(vertex)?.type!==18)throw Error('not the checked native vertex');
 for(const face of nodes.filter(x=>x.type===14)){
   const owner=N.get(face.values.shell)?.values?.body??N.get(face.values.front_shell)?.values?.body;
   if(owner!==body)continue;
   const points=new Set();
   for(let l=face.values.loop;l;l=N.get(l).values.next){
    const h=N.get(l).values.fin;
    if(!h)continue;
    let p=h;
    do{
      const fin=N.get(p).values;
      if(fin.vertex)points.add(fin.vertex);
      p=fin.forward;
    }while(p!==h);
   }
   if(!points.has(vertex))continue;
   const surf=N.get(face.values.surface);
   if(surf?.type!==50)continue;
   const pts=[...points].map(v=>N.get(N.get(v)?.values?.point)?.values?.pvec);
   if(pts.some(x=>!x))throw Error('face vertices lack geometry');
   out.push([face.index,face.values.node_id,surf.values.normal,surf.values.pvec,pts]);
 }
 return out;
}
function locate(lines,planes,extrusionNormal){
 if(lines.length!==1)return [];
 const [[pn,id,[a,z]]]=lines, way=sub(z,a),length=Math.hypot(...way);
 if(length<=T)return [];
 const u=way.map(x=>x/length);
 const out=[];
 for(const [pointer,node,N,origin,pts] of planes){
  if(Math.abs(dot(N,extrusionNormal))>1e-12||Math.abs(dot(N,sub(a,origin)))>T||Math.abs(dot(N,sub(z,origin)))>T)
     continue;
  const t=pts.map(point=>dot(sub(point,a),u));
  const lo=Math.min(...t),hi=Math.max(...t),bounded=lo>=-T&&hi<=length+T;
  if(hi-lo<=T||hi<-T||lo>length+T)continue;
  out.push([pointer,node,pn,id,bounded,Math.abs(lo)<=T&&Math.abs(hi-length)<=T]);
 }
 return out;
}


const signed=new Map(JSON.parse(fs.readFileSync(signedPath,'utf8')).rows
 .map(q=>[q[0]+':'+q[3],q[6]]));
function assignments(columns){
 const out=[];
 function next(list,depth){
  if(depth===columns.length){out.push(list);return;}
  for(const x of columns[depth])if(!list.includes(x))next([...list,x],depth+1);
 }
 next([],0);
 return out;
}
for(const dir of ['test files original','test files new','test files online']){
 const rootDir=p.join(root,dir);
 for(const rel of fs.readdirSync(rootDir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(rootDir,rel)),d=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!W.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=streams(raw),replays=new Map();
  for(const [_,i,c,name,at,names,loops] of W.get(d)){
   if(!replays.has(name))replays.set(name,replay(all,name));
   const states=replays.get(name),items=[];
   for(const [phase,step,face,body,vertex,nativeId] of loops){
    const hit=states.filter(s=>s[0]===phase&&s[1]===step);
    if(hit.length!==1)throw Error('unmatched known earlier state');
    const F=incident(hit[0][3],body,vertex);
    const slots=[];
    for(const row of names){
     if(row===null){
      const k=signed.get(d+':'+at)?.find(q=>q[0]===phase&&q[1]===step&&q[2]===vertex);
      if(!k)throw Error('missing checked signed row');
      const pointers=k[4].filter(t=>t[4]);
      slots.push(['signed',pointers,pointers,[]]);continue;
     }
     if(row[0]==='cap'){
      const matches=(y)=>F.filter(q=>Math.abs(Math.abs(q[2][1])-1)<=1e-12&&Math.abs(q[3][1]-y)<=T)
          .map(q=>q.slice(0,2));
      const cap=matches(row[2]);
      slots.push(['cap',cap,cap,matches(row[2]+1e-6)]);continue;
     }
     const [_,ordinal,sP,sId,increment]=row;
     const f=lines=>locate(lines,F,[0,1,0]).filter(t=>t[4]);
     slots.push(['side',f(sP),f(sId),f(increment)]);
    }
    const sets=(j)=>slots.map(q=>[...new Set(q[j].map(v=>v[0]))]);
    const hybrid=slots.map(q=>[...new Set([...q[1],...q[2]].map(v=>v[0]))]);
    const pFresh=assignments(sets(1)),idFresh=assignments(sets(2)), either=assignments(hybrid);
    const shifted=assignments(slots.map(q=>[...new Set(q[q[0]==='side'?3:1].map(v=>v[0]))]));
    add('anyShiftedThreeFaceAssignment',shifted.length>0);
    add('onePAssignmentInStage',pFresh.length===1);
    items.push([phase,step,vertex,nativeId,slots,pFresh,idFresh,either]);
   }
   for(let j=0;j<names.length;j++){
    const pside=new Set(items.flatMap(q=>q[4][j][1].map(v=>v[0])));
    const iside=new Set(items.flatMap(q=>q[4][j][2].map(v=>v[0])));
    const wrong=new Set(items.flatMap(q=>q[4][j][3].map(v=>v[0])));
    const kind=names[j]?.[0]??'signed';
    add(kind+'Rows');add(kind+'UniqueP',pside.size===1);add(kind+'UniqueId',iside.size===1);
    add(kind+'EitherExact',pside.size>0||iside.size>0);
    add(kind+'OnlyP',pside.size===1&&!iside.size);add(kind+'OnlyId',iside.size===1&&!pside.size);
    add(kind+'Same',pside.size===1&&iside.size===1&&[...pside][0]===[...iside][0]);
    add(kind+'Distinct',pside.size===1&&iside.size===1&&[...pside][0]!==[...iside][0]);
    add(kind+'NoMatch',!pside.size&&!iside.size);add(kind+'Shifted',wrong.size>0);
   }
   for(const [j,key] of [[5,'P'],[6,'Id'],[7,'Either']]){
    const S=new Set(items.flatMap(r=>r[j]).map(JSON.stringify));
    add(key+'UniqueAssignment',S.size===1);
    add(key+'AnyAssignment',S.size>0);
   }
   out.push([d,i,c,at,items]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
