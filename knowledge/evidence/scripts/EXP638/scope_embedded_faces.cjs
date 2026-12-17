'use strict';
// EXP-638. Check the embedded trimmed sketch face against native support planes.
const fs=require('node:fs'), p=require('node:path'), z=require('node:zlib'), {createHash}=require('node:crypto');
const [root,list,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {streams,assemble}=require(p.join(reader,'src/parasolid/partition.js'));
const {parse}=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const want=new Map(),seen=new Set(),out=[],stats={},payloads=new Set(),multiPayloads=new Set();
const add=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
for(const r of JSON.parse(fs.readFileSync(list,'utf8'))){
 if(want.has(r[0]))throw Error('more than one checked scope per part');
 want.set(r[0],r);
}
const T=1e-9,U=1e-12,L=Math.hypot, diff=(a,b)=>a.map((x,j)=>x-b[j]);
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
  const c=e.curve, V=e.v?e.v.map(x=>M.vertices.get(x)?.p):[];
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
  if(![x.e.t0,x.e.t1,y.e.t0,y.e.t1].every(Number.isFinite))return false;
  const arc=Math.abs(x.e.t1-x.e.t0),other=Math.abs(y.e.t1-y.e.t0);
  return Math.abs(arc-other)*a.r<=T;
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
  const file=fs.readFileSync(p.join(base,rel)),sha=hash(file),r=want.get(sha);
  if(!r||seen.has(sha))continue;seen.add(sha);
  const [d,i,c,scope,ref,pose,left,right,name,o,n,R,v,box,sections,boxAt]=r;
  const all=streams(file),bytes=Buffer.from(all[name]),active=name.replace(/-ResolvedFeatures$/i,'-Partition');
  const chosen=sections.filter(k=>k.mode==='frame');
  add('scopePlaneCandidates');
  if(chosen.length!==1){add('notOneEmbeddedSection');continue;}
  const r0=chosen[0], un=Buffer.concat(r0.chunks.map(([a,w])=>z.inflateSync(bytes.subarray(a+8,w))));
  if(hash(un)!==r0.digest){add('wrongEmbeddedHash');continue;}
  payloads.add(r0.digest);
  let t,M,N, whole;
  try{t=parse(un,true);if(t.error||topology(t).errors.length)throw Error('read');M=build(t);}catch(e){add('embeddedReaderStopped');continue;}
  if(M.faces.length!==1||M.faces[0].surface.type!=='plane'){add('embeddedIsNotOnePlane');continue;}
  const f=M.faces[0], xp=f.surface;
  if(!aligned(n,xp.n)||Math.abs(dot(n,diff(xp.p,o)))>T){add('embeddedPlaneDisagrees');continue;}
  add('embeddedPlaneAgrees');
  const predicted=projectedLimits(t,o,n,R,v);
  const error=predicted?Math.max(...predicted.map((x,j)=>Math.abs(x-box[j]))):null;
  add('embeddedBoundsAvailable',Number(error!==null));
  add('embeddedBoundsAgree',Number(error!==null&&error<=T));
  if(error===null||error>T)out.push([d.slice(0,8),i,c,scope,ref,pose,r0.start,'boxNotVerified',error]);
  try{const v=assemble(all,active,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync},{});whole=v.parsed;N=build(v.parsed);}catch(e){add('nativeReaderStopped');add('nativeError.'+String(e.message).toLowerCase().replace(/[^a-z ]/g,'').split(' ').slice(0,10).join(' '));continue;}
  const native=N.faces.filter(({surface:s})=>s.type==='plane'&&aligned(n,s.n)&&Math.abs(dot(n,diff(s.p,o)))<=T);
  const embedded=loops(M,f);
  const exact=native.filter(fn=>includesLoops(embedded,loops(N,fn)));
  add('comparedNativePlanes',native.length);
  const owners = new Set(native.map(f=>f.body));
  const ownerTypes = [...owners].map(k=>whole.nodes.find(x=>x.index===k)?.values?.body_type??null);
  add('oneCandidateBody',Number(owners.size===1));
  add('multipleCandidateBodies',Number(owners.size>1));
  add('faceAmbiguityInOneBody',Number(native.length>1&&owners.size===1));
  const multi = N.bodies.filter(r=>r.bodyType===1).length>1;
  if(multi){multiPayloads.add(r0.digest);add('manyFinalSolids');}
  add('multipleSolidsOneCoplanarBody',Number(multi&&owners.size===1&&ownerTypes[0]===1));
  add('matchingNativeLoops',exact.length);
  add('uniqueMatchingLoops',Number(exact.length===1));
  add('uniqueMatchingLoopsAndBox',Number(exact.length===1&&error!==null&&error<=T));
  add('resolvedCoplanarAmbiguityAndBox',Number(native.length>1&&exact.length===1&&error!==null&&error<=T));
  const ni=native.map(f=>{
   const q=loops(N,f);
   const g=q.flat();
   return [q.map(l=>l.map(x=>x?[x.c.type,x.V.length]:null)), embedded.flat().filter(e=>g.some(x=>eqEdge(e,x))).length,
      embedded.flat().filter(e=>e?.V.length===2&&g.some(x=>x?.V.length===2&&x.V.some(p=>e.V.some(q=>same(p,q))))).length,
      embedded.flat().filter(e=>e?.c?.type==='circle'&&g.some(x=>x?.c?.type==='circle'&&same(e.c.c,x.c.c)&&Math.abs(e.c.r-x.c.r)<=T)).length];
  });
  out.push([d.slice(0,8),i,c,scope,ref,pose,r0.start,'loopResult',error,native.length,exact.length,embedded.map(l=>l.length),ni.map(q=>q.slice(1)),N.bodies.length,owners.size,N.bodies.map(x=>x.bodyType),ownerTypes,boxAt]);
 }
}
if(seen.size!==want.size)throw Error('unseen fixture');
stats.uniqueEmbeddedPayloads=payloads.size;
stats.uniqueMultisolidEmbeddedPayloads=multiPayloads.size;
console.log(JSON.stringify({stats,rows:out.sort()},null,2));
