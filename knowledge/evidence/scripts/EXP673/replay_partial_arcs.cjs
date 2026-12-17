'use strict';
// Compare a scoped sketch face with each state of its own native partition.
const fs=require('node:fs'), p=require('node:path'), z=require('node:zlib'), {createHash}=require('node:crypto');
const [root,list,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js')), {parse}=xt;
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const want=new Map(),seen=new Set(),out=[],stats={},payloads=new Set();
const add=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
for(const r of JSON.parse(fs.readFileSync(list,'utf8'))){
 if(!want.has(r[0]))want.set(r[0],[]);
 want.get(r[0]).push(r);
}
const T=1e-9,U=1e-12,L=Math.hypot, diff=(a,b)=>a.map((x,j)=>x-b[j]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
// The complementary arc keeps the endpoints and tests the saved edge sense.
const opposite=process.env.OTHER_ARC==='1';
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), same=(a,b)=>L(...diff(a,b))<=T, aligned=(a,b)=>Math.abs(Math.abs(dot(a,b))-1)<=U;
const hash=b=>createHash('sha256').update(b).digest('hex');
function projectedLimits(tree,o,n,R,v){
 const values=[[],[]], axes=[0,1].map(k=>R.filter((x,i)=>i%3===k)),nodes=new Map(tree.nodes.map(n=>[n.index,n]));
 for(const item of tree.nodes)if(item.type===29){
  const a=item.values.pvec;
  for(let k=0;k<2;k++)values[k].push(dot(a,axes[k])+v[k]);
 }
 for(const edge of tree.nodes.filter(t=>t.type===16)){
  const line=nodes.get(edge.values.curve);
  if(line?.type===30)continue;
  if(line?.type!==31)return null;
  const f=nodes.get(edge.values.fin),t=nodes.get(f?.values.other);
  if(!f||!t||f.values.vertex||t.values.vertex)return null;
  for(let k=0;k<2;k++){
   const x=line.values,a=axes[k],v0=dot(a,x.centre)+v[k],r=x.radius*Math.sqrt(Math.max(0,1-dot(a,x.normal)**2));
   values[k].push(v0+r,v0-r);
  }
 }
 if(values.some(x=>!x.length))return null;
 return values.flatMap(a=>{
  const lo=Math.min(...a),hi=Math.max(...a),extra=(hi-lo)*.05;
  return [hi+extra,lo-extra];
 });
}
function loops(M,f){
 return f.loops.map(l=>l.coedges.map(k=>{
  const e=M.edges.get(k.edge); if(!e?.curve)return null;
  let c=e.curve;while(c.type==='trimmed')c=c.basis;
  const V=e.v?e.v.map(x=>M.vertices.get(x)?.p):[];
  if(V.some(x=>!x)||!(V.length===0||V.length===2))return null;
  return {c,V,e};
 }));
}
function eqEdge(x,y){
 if(!x||!y||x.c.type!==y.c.type||x.V.length!==y.V.length)return false;
 if(x.V.length&&!((same(x.V[0],y.V[0])&&same(x.V[1],y.V[1]))||
                   (same(x.V[0],y.V[1])&&same(x.V[1],y.V[0]))))return false;
 if(x.c.type==='line')return x.V.length===2;
 if(x.c.type==='circle'){
  const a=x.c,b=y.c;
  if(!same(a.c,b.c)||!aligned(a.n,b.n)||Math.abs(a.r-b.r)>T)return false;
  if(!x.V.length)return true;
  if(a.r<=T||b.r<=T||typeof x.e.sameSense!=="boolean"||typeof y.e.sameSense!=="boolean")return false;
  const midpoint=(q,flip)=>{
   const from=q.V[0].map((v,i)=>(v-q.c.c[i])/q.c.r);
   const to=q.V[1].map((v,i)=>(v-q.c.c[i])/q.c.r);
   if([from,to].some(v=>Math.abs(L(...v)-1)>T/q.c.r||Math.abs(dot(v,q.c.n))>T/q.c.r))return null;
   let sweep=Math.atan2(dot(q.c.n,cross(from,to)),dot(from,to));
   const use=q.e.sameSense!==flip;
   if(use&&sweep<=0)sweep+=Math.PI*2;
   if(!use&&sweep>=0)sweep-=Math.PI*2;
   const up=cross(q.c.n,from);
   return from.map((v,i)=>q.c.c[i]+q.c.r*(v*Math.cos(sweep/2)+up[i]*Math.sin(sweep/2)));
  };
  const ma=midpoint(x,false),mb=midpoint(y,opposite);
  return ma&&mb&&same(ma,mb);
 }
 return false;
}
function eqLoop(x,y){
 if(!x.length||x.length!==y.length)return false;
 for(let off=0;off<x.length;off++){
  let f=true,b=true;
  for(let j=0;j<x.length;j++){
   f=f&&eqEdge(x[j],y[(off+j)%x.length]);
   b=b&&eqEdge(x[j],y[(off-j+x.length)%x.length]);
  }
  if(f||b)return true;
 }
 return false;
}
function includesLoops(x,y){
 return x.length>0&&x.every(a=>y.filter(b=>eqLoop(a,b)).length===1);
}
for(const dir of ['test files new','test files online','test files original']){
 const base=p.join(root,dir);
 for(const rel of fs.readdirSync(base,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const file=fs.readFileSync(p.join(base,rel)),sha=hash(file),group=want.get(sha);
  if(!group||seen.has(sha))continue;seen.add(sha);
  const all=streams(file),states=new Map();
  for(const r of group){
  const [d,i,c,scope,ref,pose,left,right,name,o,n,R,v,box,packs,boxAt]=r;
  const bytes=Buffer.from(all[name]),active=name.replace(/-ResolvedFeatures$/i,'-Partition');
  const chosen=packs.filter(k=>k.mode==='frame');
  add('scopePlaneCandidates');
  if(chosen.length!==1){add('notOneEmbeddedSection');continue;}
  const r0=chosen[0], un=Buffer.concat(r0.chunks.map(([a,w])=>z.inflateSync(bytes.subarray(a+8,w))));
  if(hash(un)!==r0.digest){add('wrongEmbeddedHash');continue;}
  payloads.add(r0.digest);
  let t,M;
  try{t=parse(un,true);if(t.error||topology(t).errors.length)throw Error('read');M=build(t);}catch(e){add('embeddedReaderStopped');continue;}
  if(M.faces.length!==1||M.faces[0].surface.type!=='plane'){add('embeddedIsNotOnePlane');continue;}
  const f=M.faces[0], xp=f.surface;
  if(!aligned(n,xp.n)||Math.abs(dot(n,diff(xp.p,o)))>T){add('embeddedPlaneDisagrees');continue;}
  add('embeddedPlaneAgrees');
  const predicted=projectedLimits(t,o,n,R,v);
  const error=predicted?Math.max(...predicted.map((x,j)=>Math.abs(x-box[j]))):null;
  add('embeddedBoundsAvailable',Number(error!==null));
  add('embeddedBoundsAgree',Number(error!==null&&error<=T));

  const em=loops(M,f),hits=[],control=[],allIds=new Set();
  const on=y=>y.type==='plane'&&aligned(n,y.n)&&Math.abs(dot(n,diff(y.p,o)))<=T;
  const supported=em.length>0&&em.every(g=>g.length&&g.every(e=>e&&['line','circle'].includes(e.c.type)));
  if(!supported){add('embeddedLoopsNotAnalytic');continue;}
  add('analyticInput');
  const shiftedPlane=o.map((v,i)=>v+n[i]*1e-6);
  if(!states.has(active)){
   const sec=all[active]?sections(all[active],0).out:[];
   const models=[];
   let error=null;
   for(const [j,entry] of sec.entries()){
    if(entry.kind!=='partition')continue;
    const base={bytes:Buffer.from(entry.body),parsed:xt.parse(entry.body,true)};
    if(base.parsed.error){error='partitionReadError';break;}
    function check(k,trees){
     if(!trees.nodes.some(x=>x.type===12))return;
     if(topology(trees).errors.length){add('graphRejected');return;}
     let built;
     try{built=build(trees);}catch{add('bodyRejected');return;}
     const F=built.faces.filter(y=>y.surface.type==='plane').map(y=>[y,loops(built,y)]);
     models.push([k===null?'final':k.header[4]?'fork':'main',k?.id??null,F]);
    }
    check(null,base.parsed);
    const d=sec[j+1];
    if(d?.kind!=='deltas')continue;
    const result=delta(Buffer.from(d.body),base,xt,(stage,state)=>check(stage,{...base.parsed,nodes:[...state.values()]}));
    if(result.error||Object.keys(result.mismatch??{}).length){error='replayError';break;}
   }
   states.set(active,{models:error?[]:models,error:!sec.length?'missingSameConfigPartition':error});
  }
  const {models,error:stop}=states.get(active);
  if(stop){add(stop);continue;}
  add('comparedSupportedScope');
  for(const [mode,id,faces] of models){
   add(mode+'States');
   const candidates=faces.filter(([y])=>on(y.surface));
   const shifted=faces.filter(([y])=>aligned(n,y.surface.n)&&Math.abs(dot(n,diff(y.surface.p,shiftedPlane)))<=T);
   const wrong=shifted.filter(([,A])=>A.length===em.length&&includesLoops(em,A));
   if(wrong.length)control.push([mode,id,wrong.length]);
   const result=candidates.map(([y,A])=>{
    const n=em.filter(l=>A.filter(q=>eqLoop(l,q)).length===1).length;
    return [y.id,y.body,n,A.length];
   });
   const exact=result.filter(x=>x[2]===em.length&&x[3]===em.length&&x[2]>0&&
      includesLoops(faces.find(([y])=>y.id===x[0])[1],em));
   if(exact.length||mode==='final')hits.push([mode,id,candidates.length,exact,result]);
   for(const x of exact)allIds.add(x[0]);
   add(mode+'CompleteMatches',exact.length);
   add(mode+'Planes',candidates.length);
   add(mode+'RingMatches',result.reduce((n,x)=>n+x[2],0));
  }
  add('scopesWithAnyExactMatch',Number(allIds.size>0));
  add('scopesWithHistoricalExact',Number(hits.some(r=>r[0]!=='final'&&r[3].length)));
  add('scopesWithExactOnlyInHistory',Number(hits.some(r=>r[0]!=='final'&&r[3].length)&&!hits.some(r=>r[0]==='final'&&r[3].length)));
  out.push([d.slice(0,8),i,c,scope,ref,pose,r0.start,error,em.map(l=>l.length),hits,control,allIds.size,r0.digest.slice(0,16)]);
  }
 }
}
if(seen.size!==want.size)throw Error('unseen fixture');
stats.uniqueEmbeddedPayloads=payloads.size;
console.log(JSON.stringify({stats,rows:out.sort()},null,2));
