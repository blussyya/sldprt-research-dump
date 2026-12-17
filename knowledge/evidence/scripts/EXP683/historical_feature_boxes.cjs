'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,listing,reader,owners]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,N=1e-11,L=Math.hypot,tau=2*Math.PI;
const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const near=(a,b)=>L(...sub(a,b))<=T;
const mod=x=>((x%tau)+tau)%tau;
const ext=(o,v)=>{for(let i=0;i<3;i++){const j=v[i];if(j<o.min[i])o.min[i]=j;if(j>o.max[i])o.max[i]=j;}};
const fresh=()=>({min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity]});
const LITERAL=Buffer.from([255,255,1,0,18,0,...Buffer.from('moBBoxCenterData_c')]);
const O=new Set(Object.values(JSON.parse(z.gunzipSync(fs.readFileSync(owners)))).flat().filter(x=>x[6]).map(x=>x[0]+':'+x[1]+':'+x[3]));
const stats={},cases={},rows=[],seen=new Set(),W=new Map();
const add=(o,k,n=1)=>{o[k]=(o[k]??0)+n;};
for(const r of JSON.parse(fs.readFileSync(listing,'utf8'))){
 if(!W.has(r[0]))W.set(r[0],[]);
 W.get(r[0]).push(r);
}
const allowed=new Set(['plane','cylinder','cone']);
function extendEdge(box,M,e){
 if(!e||!e.curve)return false;
 let c=e.curve;while(c.type==='trimmed')c=c.basis;
 const points=e.v?e.v.map(x=>M.vertices.get(x)?.p):[];
 if(points.some(x=>!x))return false;
 if(c.type==='line'){
  if(points.length!==2)return false;
  for(const q of points)ext(box,q);
  return true;
 }
 if(c.type!=='circle'||c.r<=T)return false;
 let raw;
 if(!points.length||points.length===2&&near(points[0],points[1])){
  return c.n.every((x,j)=>{
   const d=c.r*Math.sqrt(Math.max(0,1-x*x));
   box.min[j]=Math.min(box.min[j],c.c[j]-d);
   box.max[j]=Math.max(box.max[j],c.c[j]+d);return true;
  });
 }
 if(points.length!==2)return false;
 const r=points.map(q=>sub(q,c.c));
 if(r.some(x=>Math.abs(L(...x)-c.r)>T||Math.abs(dot(x,c.n))>T))return false;
 for(const q of points)ext(box,q);
 const from=r[0].map(x=>x/c.r), up=cross(c.n,from);
 let sweep=Math.atan2(dot(up,r[1]),dot(from,r[1]));
 if(e.sameSense&&sweep<=0)sweep+=tau;
 if(!e.sameSense&&sweep>=0)sweep-=tau;
 for(let j=0;j<3;j++){
  const a=Math.atan2(up[j],from[j]);
  for(const th of [a,a+Math.PI]){
   const gap=e.sameSense?mod(th):mod(-th);
   if(gap>Math.abs(sweep)+N)continue;
   const value=c.c[j]+c.r*(from[j]*Math.cos(th)+up[j]*Math.sin(th));
   box.min[j]=Math.min(box.min[j],value);
   box.max[j]=Math.max(box.max[j],value);
  }
 }
 return true;
}
function sum(box){
 if(!box.min.every(Number.isFinite)||!box.max.every(Number.isFinite))return null;
 const mid=box.min.map((x,i)=>(x+box.max[i])/2);
 const d=box.max.map((x,i)=>x-box.min[i]);
 return [mid,L(...d),Math.max(...d)];
}
function scope(M,bodyIndex){
 const B=[];
 for(const b of bodyIndex){
  if(b.bodyType!==1)continue;
  const faces=M.faces.filter(f=>f.body===b.id);
  if(!faces.length||faces.some(f=>!allowed.has(f.surface.type)))continue;
  const set=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(k=>k.edge))));
  if(!set.size)continue;
  const box=fresh();let ok=true;
  for(const e of set)if(!extendEdge(box,M,M.edges.get(e))){ok=false;break;}
  const q=ok?sum(box):null;
  if(q)B.push([b.id,q,box]);
 }
 if(B.length>1&&B.length===bodyIndex.filter(b=>b.bodyType===1).length){
  const U=fresh();
  for(const [, ,x] of B){ext(U,x.min);ext(U,x.max);}
  B.push([null,sum(U),U]);
 }
 return B;
}
function states(all,name){
 const rn=name.replace(/-ResolvedFeatures$/,'-Partition');
 if(!all[rn])return {error:'no partition'};
 const S=sections(all[rn],0).out,D=[];
 for(const [j,s] of S.entries()){
  if(s.kind!=='partition')continue;
  const base={bytes:Buffer.from(s.body),parsed:xt.parse(s.body,true)};
  if(base.parsed.error)return {error:'read partition'};
  function load(n,state){
   if(!state.nodes.some(x=>x.type===12)||topology(state).errors.length)return;
   const tag=n===null?'current':n.header[4]?'fork':'history';
   try{
    const M=build(state);
    const bodyIndex=state.nodes.filter(x=>x.type===12).map(x=>({id:x.index,bodyType:x.values.body_type}));
    const bodyIDs=bodyIndex.filter(b=>b.bodyType===1).map(b=>b.id);
    D.push([tag,n?.id??null,scope(M,bodyIndex),bodyIDs]);
   }catch{}
  }
  load(null,base.parsed);
  const e=S[j+1];
  if(e?.kind==='deltas'){
   const r=delta(Buffer.from(e.body),base,xt,(n,state)=>load(n,{...base.parsed,nodes:[...state.values()]}));
   if(r.error||Object.keys(r.mismatch??{}).length)return {error:'replay'};
  }
 }
 return {values:D};
}
for(const folder of ['test files original','test files new','test files online']){
 const r=p.join(root,folder);
 for(const s of fs.readdirSync(r,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(s)||s.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(r,s)),h=createHash('sha256').update(bytes).digest('hex'),wanted=W.get(h);
  if(!wanted||seen.has(h))continue;seen.add(h);
  const all=streams(bytes),C=new Map();
  for(const [d,i,c,name,at,owner,kind,box,n,tag,before] of wanted){
   const count=cases[kind]??{};
   cases[kind]=count;
   add(count,'record');
   if(!C.has(name))C.set(name,states(all,name));
   const H=C.get(name);
   if(H.error){add(count,'archiveError');continue;}
   const tally={},m=[],control=[],shifted=[],bodyIDs=new Set();
   const exactOwner=O.has(d+':'+i+':'+(at-LITERAL.length));
   add(count,'directArchiveOwner',Number(exactOwner));
   const currentComplete=H.values.filter(x=>x[0]==='current');
   const full=Boolean(currentComplete.length)&&currentComplete.every(([phase,k,states,B])=>B.length>0&&B.every(id=>states.some(x=>x[0]===id)));
   if(full)add(count,'fullyComparedCurrent');
   for(const [phase,k,states,allBodies] of H.values){
    for(const [id,r] of states){
     add(tally,phase+'Comparisons');
     const e=L(...sub(r[0],box.slice(0,3))),v=Math.abs(r[1]-box[3]),w=Math.abs(r[2]-box[3]);
     if(e<=T&&v<=T){m.push([phase,k,id,e,v,allBodies]);if(id!==null)bodyIDs.add(id);}
     if(e<=T&&w<=T)control.push([phase,k,id]);
     const test=[box[0]+1e-8,box[1],box[2]];
     if(near(r[0],test)&&v<=T)shifted.push([phase,k,id]);
    }
   }
   if(!Object.keys(tally).length)continue;
   add(count,'geometryCompared');
   const current=m.some(x=>x[0]==='current'),prior=m.some(x=>x[0]!=='current');
   add(count,'currentMatch',Number(current));
   add(count,'historicalMatch',Number(prior));
   add(count,'historicalOnly',Number(!current&&prior));
   add(count,'historicalOnlyOneMatchedStateAndBody',Number(!current&&prior&&m.length===1&&m[0][2]!==null));
   add(count,'maxSpanControl',Number(control.length>0));
   add(count,'centerShiftControl',Number(shifted.length>0));
   add(count,'historicalOnlyWithCompleteFinal',Number(!current&&prior&&full));
   add(count,'uniqueHistoricalOnlyWithCompleteFinal',Number(!current&&prior&&full&&m.length===1&&m[0][2]!==null));
   add(count,'historicalMatchWithDirectArchiveOwner',Number(prior&&exactOwner));
   add(count,'historicalOnlyWithDirectArchiveOwner',Number(prior&&!current&&exactOwner));
   if(m.length)rows.push([d.slice(0,8),i,c,at,owner,kind,before,n,tag,tally,m,control,bodyIDs.size,full,exactOwner,shifted]);
  }
 }
}
for(const q of Object.values(cases))for(const [k,n] of Object.entries(q))add(stats,k,n);
console.log(JSON.stringify({stats,byType:cases,rows:rows.sort()},null,2));
