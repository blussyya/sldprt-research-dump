'use strict';
const fs=require('node:fs'), p=require('node:path'),{createHash}=require('node:crypto');
const [root,points,faces,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,L=Math.hypot;
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), near=(a,b)=>L(...sub(a,b))<=T;
const W=new Map(),F=new Map(),seen=new Set(),counts={},out=[];
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};


for(const row of JSON.parse(fs.readFileSync(points,'utf8')).rows){
 if(!W.has(row[0]))W.set(row[0],[]);
 W.get(row[0]).push(row);
}
for(const r of JSON.parse(fs.readFileSync(faces,'utf8')).rows){
 const d=r[0], prior=F.get(d)??[];
 if(!prior.some(q=>q[0]===r[1]&&JSON.stringify(q[1])===JSON.stringify(r[11])))prior.push([r[1],r[11]]);
 F.set(d,prior);
}
function planes(nodes){
 const N=new Map(nodes.map(x=>[x.index,x]));
 const out=[];
 for(const face of nodes.filter(x=>x.type===14)){
  const surf=N.get(face.values.surface);
  if(surf?.type!==50)continue;
  const Q=new Set();
  for(let l=face.values.loop;l;l=N.get(l).values.next){
   const h=N.get(l).values.fin; if(!h)continue;
   let p=h;
   do{
     const fin=N.get(p).values;
     if(fin.vertex)Q.add(fin.vertex);
     p=fin.forward;
   }while(p!==h);
  }
  const pts=[...Q].map(v=>N.get(N.get(v).values.point).values.pvec);
  out.push([face.index,face.values.node_id,surf.values.normal,pts]);
 }
 return out;
}
function trace(endpoints,faces,O,R,tol=1e-9){
 if(endpoints.length!==2)return [];
 const dx=endpoints[1].map((x,j)=>x-endpoints[0][j]),len=Math.hypot(...dx);
 if(len<=tol)return [];
 const axes=[0,1,2].map(j=>R.filter((_,k)=>k%3===j));
 const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
 const toLocal=x=>axes.slice(0,2).map(q=>dot(x.map((y,j)=>y-O[j]),q));
 const hit=[];
 for(const [index,id,normal,vertices] of faces){
  if(Math.abs(dot(normal,axes[2]))>1e-12||vertices.length<3)continue;
  const f=vertices.map(toLocal),rot=f.map(q=>q.map((x,j)=>x-endpoints[0][j]));
  if(rot.some(q=>Math.abs(dx[0]*q[1]-dx[1]*q[0])/len>tol))continue;
  const longitudinal=rot.map(q=>dot(q,dx)/len),a=Math.min(...longitudinal),b=Math.max(...longitudinal);
  if(Math.abs(a)>tol||Math.abs(b-len)>tol)continue;
  hit.push([index,id,vertices.length]);
 }
 return hit;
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



for(const dir of ['test files original','test files new','test files online']){
 const a=p.join(root,dir);
 for(const rel of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(a,rel)),full=createHash('sha256').update(raw).digest('hex'),d=full.slice(0,8);
  if(!W.has(full)||!F.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=streams(raw), cache=new Map();
  for(const row of W.get(full)){
   const [_,i,c,name,sketch,at,cls,feature,key,Ps,IDs,A,B,pose,[plane,z,O,N,R]]=row;
   const rawTag=Buffer.from(all[name]).readUInt32LE(at+18);
   if(!cache.has(name))cache.set(name,replay(all,name).map(([phase,id,_,nodes])=>[phase,id,planes(nodes)]));
   const states=cache.get(name), prior=F.get(d).filter(q=>q[0]===i).flatMap(q=>q[1]);
   const byP=[],byID=[],control=[];
   for(const [phase,stage,Faces] of states){
    const early=prior.some(q=>q[0]===phase&&q[1]===stage);
    const mk=ends=>trace(ends,Faces,O,R).map(q=>[phase,stage,early,...q,rawTag===q[0]||rawTag===q[1]]);
    byP.push(...mk(A));byID.push(...mk(B));control.push(...mk(A.map(v=>[v[0]+1e-6,v[1]])));
   }
   const any=(r,test)=>r.some(test),changed=r=>r.filter(q=>!q[2]);
   add('receivers');
   add('pExact',Number(Boolean(byP.length)));
   add('pInPreCut',Number(any(byP,q=>q[2])));
   add('pAfter',Number(changed(byP).length>0));
   add('idExact',Number(Boolean(byID.length)));
   add('idInPreCut',Number(any(byID,q=>q[2])));
   add('idAfter',Number(changed(byID).length>0));
   add('pExactRawWord',Number(any(byP,q=>q[6])));
   add('idExactRawWord',Number(any(byID,q=>q[6])));
   add('shiftedControl',Number(Boolean(control.length)));
   out.push([d,i,c,at,feature,key,rawTag,Ps,IDs,byP,byID,control.length]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
