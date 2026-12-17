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

for(const row of JSON.parse(fs.readFileSync(points,'utf8')).edgeEnds){
 if(row[0]==='iceScopeFaceNames')W.set(row[1],row);
}
for(const r of JSON.parse(fs.readFileSync(faces,'utf8')).rows){
 const d=r[0], prior=F.get(d)??[];
 if(!prior.some(q=>q[0]===r[1]&&JSON.stringify(q[1])===JSON.stringify(r[11])))prior.push([r[1],r[11]]);
 F.set(d,prior);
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
  const all=streams(raw);
  const group=Object.keys(all).filter(n=>n.endsWith('-ResolvedFeatures'));
  const possible=F.get(d);
  if(possible.length!==1||group.length!==1)throw Error('unmatched body scope');
  const [[i,candidates]]=possible;
  const data=replay(all,group[0]);
  const results=[];
  for(const [phase,stage,supportFace,body] of candidates){
   const found=data.filter(x=>x[0]===phase&&x[1]===stage);
   if(found.length!==1)continue;
   results.push([phase,stage,supportFace,body,scopeFaces(found[0][3],body)]);
  }
  out.push([d,i,W.get(d)[2],W.get(d)[3],W.get(d)[6],results]);
  add('scopes');
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
