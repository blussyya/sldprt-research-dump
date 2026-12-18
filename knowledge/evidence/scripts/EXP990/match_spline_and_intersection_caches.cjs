'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,census,baseline]=process.argv.slice(2,6).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {topology}=require(p.join(reader,'src/parasolid/topology')),{build}=require(p.join(reader,'src/brep/native')),
 {edgePath}=require(p.join(reader,'src/brep/volume')),G=require(p.join(reader,'src/geom/eval'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {add,sub,mul,dot,dist,norm,cross}=G,T=1e-9,A=1e-11;
const H=require('node:child_process').execFileSync('xz',['-dc',census]);
const selected=new Map(),rows=[],counts={};
const ghost=process.argv[6]==='--ghost';
const prior=JSON.parse(require('node:child_process').execFileSync('xz',['-dc',baseline],{maxBuffer:16*1024*1024}));
const wanted=new Set(prior.rows.filter(r=>ghost?['no match','missing partition'].includes(r.status):r.status==='unsupported loop').map(r=>r.file+':'+r.configuration+':'+r.at));
const supported=['line','circle','ellipse','bspline','spcurve','intersection'];
const inc=(name,n=1)=>counts[name]=(counts[name]??0)+n;
const hash=b=>createHash('sha256').update(b).digest('hex');
for(const q of JSON.parse(H).rows){
 if(!wanted.has(q.file+':'+q.configuration+':'+q.at))continue;
 if(!selected.has(q.file))selected.set(q.file,new Map());
 const scopes=selected.get(q.file);
 if(!scopes.has(q.configuration))scopes.set(q.configuration,[]);
 scopes.get(q.configuration).push(q);
 inc('singlePlaneCaches');
}
function finite(v){return v?.length===3&&v.every(Number.isFinite);}
function describe(M,f){
 if(!f.loops.length)return null;
 const loops=f.loops.map(L=>L.coedges.map(co=>{
  const e=M.edges.get(co.edge);
  if(!e)return null;
  const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  if(!supported.includes(c.type))return null;
  const points=e.v?.map(i=>M.vertices.get(i)?.p)??null;
  if(points&&(points.length!==2||!points.every(finite)))return null;
  if(c.type==='line')return points?{c,points,display:e.displayId}:null;
  if(c.type==='intersection'){
   if(!points||!c.chart||c.chart.length<2||!c.chart.every(finite)||!finite(c.start?.p)||!finite(c.end?.p))return null;
   return {c,points,display:e.displayId};
  }
  if(c.type==='bspline'||c.type==='spcurve'){
   if(!points)return null;
   let t0,t1;
   if(e.curve.type==='trimmed'){
    const {t0:a,t1:b}=e.curve;
    try{
     const A=G.curvePoint(c,a),B=G.curvePoint(c,b);
     if(dist(A,points[0])<=T&&dist(B,points[1])<=T){t0=a;t1=b;}
     else if(dist(B,points[0])<=T&&dist(A,points[1])<=T){t0=b;t1=a;}
    }catch(e){}
   }
   if(t0===undefined)({t0,t1}=edgePath(e,M.vertices));
   if(!Number.isFinite(t0)||!Number.isFinite(t1)||t0===t1)return null;
   const sample=Array.from({length:17},(_,i)=>G.curvePoint(c,t0+(t1-t0)*i/16));
   if(!sample.every(finite)||dist(sample[0],points[0])>T||dist(sample[16],points[1])>T)return null;
   return {c,points,sample,display:e.displayId};
  }
  if(!finite(c.c)||!finite(c.n)||!(c.type==='circle'?c.r>0:c.r1>0&&c.r2>0&&finite(c.x)))return null;
  let span=null,inside=null;
  if(points){
   const v=edgePath(e,M.vertices);
   if(!Number.isFinite(v.t0)||!Number.isFinite(v.t1))return null;
   span=Math.abs(v.t1-v.t0);
   if(!(span>0&&span<=2*Math.PI+1e-9))return null;
   inside=[.25,.5,.75].map(k=>G.curvePoint(v.c,v.t0+(v.t1-v.t0)*k));
   if(!inside.every(finite))return null;
  }
  return {c,points,span,inside,display:e.displayId};
 }));
 if(loops.some(l=>!l.length||l.some(q=>!q)))return null;
 const form=loops.map(row=>row.map(q=>q.c.type+(q.points?'_open':'_closed')).sort().join(',')).sort().join(';');
 return {loops,form,normal:f.surface.n,x:f.surface.x,point:f.surface.p,face:f.id,body:f.body};
}
function sameParameters(x,y){
 if(x===y)return true;
 if(typeof x!==typeof y)return false;
 if(typeof x==='number')return Math.abs(x-y)<=1e-12;
 if(!x||!y)return false;
 if(typeof x!=='object')return false;
 const ignore=new Set(['node','nodeId']);
 const a=Object.keys(x).filter(k=>!ignore.has(k)),b=Object.keys(y).filter(k=>!ignore.has(k));
 return a.length===b.length&&a.every(k=>Object.hasOwn(y,k)&&sameParameters(x[k],y[k]));
}
function distances(a,b,d,reverse){
 if(a.length!==b.length)return Infinity;
 return Math.max(...a.map((q,i)=>dist(add(q,d),b[reverse?b.length-1-i:i])));
}
function edge(a,b,d){
 const C=a.c,D=b.c;
 if(C.type!==D.type||!!a.points!==!!b.points)return Infinity;
 if(C.type==='intersection'){
  if(C.chart.length!==D.chart.length||![[0,1],[1,0]].some(([i,j])=>
   sameParameters(C.surfaces[0],D.surfaces[i])&&sameParameters(C.surfaces[1],D.surfaces[j])))return Infinity;
  const endOk=[false,true].filter(r=>distances(a.points,b.points,d,r)<=T);
  if(!endOk.length)return Infinity;
  const card=[C.start,C.end],oth=[D.start,D.end];
  return Math.min(...[false,true].filter(r=>card.every((x,i)=>x.type===oth[r?1-i:i].type&&
   dist(add(x.p,d),oth[r?1-i:i].p)<=T)).map(r=>Math.max(distances(C.chart,D.chart,d,r),
   Math.min(...endOk.map(k=>distances(a.points,b.points,d,k))))));
 }
 if(a.sample)return Math.min(distances(a.sample,b.sample,d,false),distances(a.sample,b.sample,d,true));
 let max=0;
 if(C.type!=='line'){
  if(norm(cross(C.n,D.n))>A)return Infinity;
  max=dist(add(C.c,d),D.c);
  if(C.type==='circle')max=Math.max(max,Math.abs(C.r-D.r));
  else{
   if(norm(cross(C.x,D.x))>A)return Infinity;
   max=Math.max(max,Math.abs(C.r1-D.r1),Math.abs(C.r2-D.r2));
  }
 }
 if(!a.points)return max;
 const p0=a.points.map(q=>add(q,d)),p1=b.points;
 if(a.inside){
  if(Math.abs(a.span-b.span)>A)return Infinity;
  p0.splice(1,0,...a.inside.map(q=>add(q,d)));
 }
 const other=b.inside?[p1[0],...b.inside,p1[1]]:p1;
 const same=Math.max(...p0.map((q,i)=>dist(q,other[i])));
 const rev=Math.max(...p0.map((q,i)=>dist(q,other[other.length-1-i])));
 return Math.max(max,Math.min(same,rev));
}
function rim(a,b,d){
 const n=a.length;
 if(n!==b.length)return null;
 let best=null;
 for(let j=0;j<n;j++){
  if(edge(a[0],b[j],d)>T)continue;
  for(const sign of n>2?[1,-1]:[1]){
   let max=0,shared=0;
   for(let i=0;i<n;i++){
    const k=(j+n+i*sign)%n;
    max=Math.max(max,edge(a[i],b[k],d));
    if(max>T)break;
    if(a[i].display>0&&a[i].display===b[k].display)shared++;
   }
   if(max<=T&&(!best||max<best.max))best={max,shared};
  }
 }
 return best;
}
function face(a,b,d){
 const options=a.loops.map(l=>b.loops.flatMap((r,j)=>{const m=rim(l,r,d);return m?[{j,...m}]:[];}));
 if(options.some(q=>!q.length))return null;
 const chosen=new Map();
 function assign(i,visited){
  for(const q of options[i]){
   if(visited.has(q.j))continue;
   visited.add(q.j);
   if(!chosen.has(q.j)||assign(chosen.get(q.j).i,visited)){
    chosen.set(q.j,{i,...q});
    return true;
   }
  }
  return false;
 }
 for(let i=0;i<options.length;i++)if(!assign(i,new Set()))return null;
 return {error:Math.max(...[...chosen.values()].map(q=>q.max)),displayTags:[...chosen.values()].reduce((a,q)=>a+q.shared,0)};
}
function scan(x,state,targets){
 const types=topology(x);
 if(types.errors.length){inc('invalidNativeStates');return;}
 let M;
 try{M=build(x);}catch(e){inc('invalidNativeBuilds');return;}
 inc('checkedNativeStates');
 for(const f of M.faces){
  if(f.surface.type!=='plane'||!targets.some(q=>q.shape.loops.length===f.loops.length))continue;
  let S;
  try{S=describe(M,f);}catch(e){inc('invalidFaceParameters');continue;}
  if(!S)continue;
  for(const q of targets){
   const C=q.shape;
   if(S.form!==C.form||norm(cross(C.normal,S.normal))>A)continue;
   const at=dot(sub(S.point,C.point),C.normal),d=mul(C.normal,at);
   inc('comparedNativeFaces');
   const direct=Math.abs(at)<=T,result=face(C,S,direct?[0,0,0]:d);
   if(!result)continue;
   inc('perturbedControls');
   if(face(C,S,add(direct?[0,0,0]:d,mul(C.x,1e-6))))inc('perturbedMatches');
   (direct?q.direct:q.shift).push({state,face:S.face,body:S.body,planeDistance:at,...result});
  }
 }
}
for(const n of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(n)||n.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,n)),digest=hash(bytes),scopes=selected.get(digest);
 if(!scopes)continue;
 selected.delete(digest);
 const streams=P.streams(bytes);
 for(const [cfg,frames] of scopes){
  const suffix='Config-'+cfg+'-ResolvedFeatures';
  const names=Object.keys(streams).filter(k=>k===suffix||k.endsWith('/'+suffix));
  if(names.length!==1)throw Error('missing or ambiguous cache configuration '+digest);
  const [name]=names;
  const data=Buffer.from(streams[name]);
  const targets=[];
  for(const q of frames){
   const body=Buffer.concat(q.chunks.map(([start,end])=>z.inflateSync(data.subarray(start+8,end))));
   if(hash(body)!==q.payload)throw Error('cache payload changed '+digest);
   const x=XT.parse(body,true);
   const r={file:digest,code:q.code,configuration:cfg,at:q.at,payload:q.payload,direct:[],shift:[]};
   rows.push(r);
   if(topology(x).errors.length){r.status='cache topology';continue;}
   const M=build(x);
   let shape;
   try{shape=describe(M,M.faces[0]);}catch(e){}
   if(!shape){r.status='unsupported loop';continue;}
   r.loops=shape.loops.map(l=>l.length);
   r.curves={};
   for(const e of shape.loops.flat())r.curves[e.c.type]=(r.curves[e.c.type]??0)+1;
   targets.push({...r,shape,row:r});
  }
  if(!targets.length)continue;
  const native=streams[name.replace(/ResolvedFeatures$/,ghost?'GhostPartition':'Partition')];
  if(!native){
   for(const q of targets)q.row.status='missing partition';
   continue;
  }
  let sections;
  try{sections=P.sections(native,0).out;}catch(e){
   for(const q of targets)q.row.status='partition framing';
   continue;
  }
  const heads=sections.flatMap((s,i)=>s.kind==='partition'?[i]:[]);
  if(!heads.length){
   for(const q of targets)q.row.status='no partition head';
   continue;
  }
  for(const i of heads){
   const bytes=Buffer.from(sections[i].body),x=XT.parse(bytes,true);
   if(x.error){inc('invalidPartitionHeads');continue;}
   scan(x,i+':head',targets);
   if(sections[i+1]?.kind!=='deltas')continue;
   const history=delta(Buffer.from(sections[i+1].body),{bytes,parsed:x},XT,(g,live)=>{
    scan({...x,nodes:[...live.values()]},i+':'+g.id,targets);
   });
   if(history.error||Object.keys(history.mismatch??{}).length)inc('invalidHistorySections');
  }
  for(const q of targets)q.row.status=q.direct.some(r=>r.state.endsWith(':head'))?'partition head':
   q.direct.length?'history only':q.shift.length?'normal translation only':'no match';
 }
}
if(selected.size)throw Error('missing fixtures: '+selected.size);
for(const r of rows)inc(r.status);
rows.sort((a,b)=>a.file.localeCompare(b.file)||a.configuration-b.configuration||a.at-b.at);
console.log(JSON.stringify({counts,rows},null,2));
