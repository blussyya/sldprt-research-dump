'use strict';
const fs=require('node:fs'), p=require('node:path'),{createHash}=require('node:crypto');
const [root,points,faces,reader,names]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,L=Math.hypot;
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), near=(a,b)=>L(...sub(a,b))<=T;
const W=new Map(),F=new Map(),seen=new Set(),counts={},out=[];
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};


const namesByCase=new Map(JSON.parse(fs.readFileSync(names,'utf8')).edgeEnds
  .filter(r=>r[0]==='iceActualChooserName').map(r=>[r[1],r]));
for(const row of JSON.parse(fs.readFileSync(points,'utf8')).rows){
 if(new Set(row[9].map(x=>x[3])).size===2){
  W.set(row[0],[row,namesByCase.get(row[0])]);
 }
}
for(const r of JSON.parse(fs.readFileSync(faces,'utf8')).rows){
 const d=r[0], prior=F.get(d)??[];
 if(!prior.some(q=>q[0]===r[1]&&JSON.stringify(q[1])===JSON.stringify(r[11])))prior.push([r[1],r[11]]);
 F.set(d,prior);
}
function linear(y,z){return y.reduce((s,x,i)=>s+x*z[i],0);}
function planeOf(N,x){
 const surf=N.get(x?.values?.surface);
 return surf?.type===50?[surf.values.normal,surf.values.pvec]:null;
}
function neighbours(N,face){
 const names=new Set();
 for(let l=face.values.loop;l;l=N.get(l).values.next){
  const h=N.get(l).values.fin;
  if(!h)continue;
  let p=h;
  do{
   const fin=N.get(p).values;
   const peer=N.get(N.get(fin.other)?.values?.loop)?.values?.face;
   if(peer&&peer!==face.index)names.add(peer);
   p=fin.forward;
  }while(p!==h);
 }
 return [...names].map(a=>N.get(a));
}
function matchesPlane(a,b){
 if(!a||!b)return false;
 const [N,O]=a,[V,Q]=b;
 return Math.abs(Math.abs(linear(N,V))-1)<1e-12&&Math.abs(linear(N,O.map((x,j)=>x-Q[j])))<=1e-9;
}
function scopeFaces(nodes,body){
 const N=new Map(nodes.map(x=>[x.index,x]));
 const indexFace=(t)=>N.get(t)?.values;
 const bodyOf=(face)=>indexFace(face.values.shell)?.body??indexFace(face.values.front_shell)?.body;
 const all=nodes.filter(x=>x.type===14&&bodyOf(x)===body);
 function describe(face){
  const surf=N.get(face.values.surface);
  if(surf?.type!==50)return null;
  const members=new Set(),peers=new Set();
  for(let i=face.values.loop;i;i=N.get(i).values.next){
   const first=N.get(i).values.fin;
   if(!first)return null;
   let p=first;
   do{
    const fin=N.get(p).values;
    if(fin.vertex)members.add(fin.vertex);
    const partner=N.get(fin.other)?.values,nearFace=N.get(partner?.loop)?.values?.face;
    if(nearFace&&nearFace!==face.index)peers.add(nearFace);
    p=fin.forward;
   }while(p!==first);
  }
  const points=[...members].map(v=>N.get(N.get(v)?.values?.point)?.values?.pvec);
  if(points.some(x=>!x))return null;
  return [face.index,face.values.node_id,surf.values.normal,surf.values.pvec,points,[...peers]];
 }
 const desc=all.map(describe).filter(Boolean),ids=new Set(desc.map(q=>q[0]));
 return desc.filter(q=>q[5].every(x=>ids.has(x)));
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
  if(!W.has(d)||!F.has(d)||seen.has(d))continue;
  seen.add(d);
  const all=streams(raw), [match,names]=W.get(d);
  const keys=Object.keys(all).filter(n=>n.endsWith('-ResolvedFeatures'));
  const possible=F.get(d);
  if(possible.length!==1||keys.length!==1)throw Error('unmatched body scope');
  const [[i,candidates]]=possible, data=replay(all,keys[0]);
  const map=(phase,stage)=>data.filter(x=>x[0]===phase&&x[1]===stage);
  const prem=[];
  for(const [phase,stage,supportFace,body] of candidates){
   const prior=map(phase,stage);
   if(prior.length!==1)continue;
   const old=scopeFaces(prior[0][3],body);
   prem.push([phase,stage,body,old]);
  }
  const projection=match[9];
  const outputs=[];
  for(const [phase,stage,early,index,nodeID,count,word] of projection){
   const found=map(phase,stage);
   if(found.length!==1)continue;
   const N=new Map(found[0][3].map(x=>[x.index,x]));
   const face=N.get(index);
   if(face?.type!==14||face.values.node_id!==nodeID)throw Error('later face identity mismatch');
   const near=neighbours(N,face);
   const joined=[];
   for(const [_,__,body,old] of prem){
    const neighboursByPlane=near.map(f=>[f.index,f.values.node_id,
                       old.filter(x=>matchesPlane([x[2],x[3]],planeOf(N,f))).map(x=>x[0])]);
    joined.push([body,neighboursByPlane]);
   }
   outputs.push([phase,stage,index,nodeID,joined]);
  }
  out.push([d,i,match[2],match[3],match[4],match[5],names.at(-1),prem,outputs]);
  add('scopes');
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
