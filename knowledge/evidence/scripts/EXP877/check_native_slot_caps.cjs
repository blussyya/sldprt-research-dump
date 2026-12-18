'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_slot_cut_profiles.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
let raw;
search: for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 if(!fs.existsSync(dir))continue;
 for(const path of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(path))continue;
  const data=fs.readFileSync(p.join(dir,path));
  if(createHash('sha256').update(data).digest('hex')===A.file){raw=data;break search;}
 }
}
assert(raw);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const S=P.streams(raw),name=ix.streams[A.stream].name,b=S[name.replace(/-ResolvedFeatures$/,'-Partition')];
const N=P.sections(b,0).out,OUT=[];
const T=1e-9;
const add=G.add,sub=G.sub,mul=G.mul,dot=G.dot,dist=G.dist;
function matrix(R,v){return [0,1,2].map(i=>dot(R.slice(3*i,3*i+3),v));}
function shape(F,profile){
 const [,R,T]=F;
 const conv=x=>matrix(R,sub([...x,0],T));
 const n=matrix(R,[0,0,1]),p=conv([0,0]);
 const want=profile[2].map(([type,U,V,O,sign])=>{
  const u=conv(U),v=conv(V);
  if(type==='line')return {type,u,v};
  const center=conv(O),r=dist(u,center);
  const radial=sub([...U,0],[...O,0]);
  const mid=matrix(R,[-sign*radial[1],sign*radial[0],0]);
  return {type,u,v,center,r,mid:add(center,mid)};
 });
 const [l0,l1,a0,a1]=want;
 const next=Math.min(dist(l0.v,a0.u),dist(l0.v,a0.v))<T;
 return {nominal:profile[0],n,p,want:[l0,next?a0:a1,l1,next?a1:a0]};
}
function measured(M,e){
 if(!e?.v||!e.v.every(v=>M.vertices.has(v))||!['circle','line'].includes(e.curve.type))return null;
 const [u,v]=e.v.map(k=>M.vertices.get(k).p);
 if(e.curve.type==='line')return {id:e.id,type:'line',u,v};
 const path=edgePath(e,M.vertices);
 return {id:e.id,type:'circle',u,v,center:e.curve.c,r:e.curve.r,mid:G.curvePoint(path.c,(path.t0+path.t1)/2),span:Math.abs(path.t1-path.t0)};
}
function compare(want,loop,D,sign=1){
 const dv=mul(want.n,D),J=loop;
 const moved=want.want.map(v=>({type:v.type,u:add(v.u,dv),v:add(v.v,dv),r:v.r,
                                center:v.center?add(v.center,dv):null,mid:v.mid?add(v.mid,dv):null}));
 function distEdge(a,b){
  if(a.type!==b.type)return Infinity;
  let residual=Math.min(Math.max(dist(a.u,b.u),dist(a.v,b.v)),Math.max(dist(a.u,b.v),dist(a.v,b.u)));
  if(a.type==='circle'){
   const chosen=sign===1?a.mid:sub(mul(a.center,2),a.mid);
   residual=Math.max(residual,dist(a.center,b.center),Math.abs(a.r-b.r),dist(chosen,b.mid));
   if(Math.abs(b.span-Math.PI)>1e-12)return Infinity;
  }
  return residual;
 }
 const rank=[];
 for(const s of [-1,1])for(let k=0;k<4;k++){
  const map=[0,1,2,3].map(j=>(k+j*s+4)%4),v=map.map((q,j)=>distEdge(moved[j],J[q]));
  rank.push({max:Math.max(...v),position:map.map(k=>J[k].id),s,D});
 }
 return rank.sort((a,b)=>a.max-b.max)[0];
}
function collect(x,id,prior){
 const D=new Map(x.nodes.map(q=>[q.index,q])),owners=new Map(),atoms=new Map();
 for(const q of x.nodes.filter(v=>v.type===81)){
  const label=D.get(D.get(q.values.definition)?.values?.identifier)?.values?.string;
  const v=D.get(q.values.owner);if(!v||v.type!==12)continue;
  if(label!=='LAST_BODY_MODIFYING_FEATURE_ID'&&label!=='ATOM_ID_2001')continue;
  const w=q.values.fields.flatMap(i=>D.get(i)?.type===82?Array.from(D.get(i).values.values):[]);
  if(w.length===1)(label==='ATOM_ID_2001'?atoms:owners).set(v.index,w[0]);
 }
 if(![8197,8175].includes(id))return;
 const M=build(x),f0=M.faces.filter(f=>f.surface.type==='plane'&&owners.get(f.body)===(id===8175?A.owner:A.priorOwner));
 if(topology(x).errors.length)throw Error('native topology');
 if(id===8197){
  for(const [identity,want] of [[48,0],[1,A.priorDepth]]){
   const f=f0.find(x=>x.id===identity);assert(f&&Math.abs(f.surface.p[1]-want)<T);
   assert(Math.abs(Math.abs(f.surface.n[1])-1)<1e-12);
  }
 }
 const frames=[];
 for(const Z of A.frames){
  const wants=A.slots.map(q=>shape(Z,q)),groups=[];
  for(const f of f0){
   if(Math.abs(Math.abs(dot(f.surface.n,wants[0].n))-1)>1e-12)continue;
   const good=[];
   for(const [li,l] of f.loops.entries()){
    if(l.coedges.length!==4)continue;
    const L=l.coedges.map(q=>measured(M,M.edges.get(q.edge)));
    if(L.some(x=>!x)||L.filter(q=>q.type==='circle').length!==2)continue;
    for(const w of wants){
     const level=dot(sub(f.surface.p,w.p),w.n);
     const D=[0,-A.priorDepth].find(a=>Math.abs(a-level)<T);
     if(D===undefined)continue;
     const fit=compare(w,L,D);
     if(fit.max<T)good.push({slot:w.nominal,loop:li,...fit,wrongArc:compare(w,L,D,-1).max,
                             wrongLevel:compare(w,L,D+1e-6).max});
    }
   }
   if(good.length)groups.push({face:f.id,body:f.body,atom:atoms.get(f.body),modifier:owners.get(f.body),loops:f.loops.length,matched:good});
  }
  frames.push([Z[0],groups]);
 }
 OUT.push({id,prior,frames,ownerBodies:[...owners].filter(q=>[A.priorOwner,A.owner].includes(q[1])).map(([i,own])=>[i,atoms.get(i),own])});
}
for(const [j,s] of N.entries()){
 if(s.kind!=='partition')continue;
 const bytes=Buffer.from(s.body),x=X.parse(bytes,true);if(x.error)throw Error(x.error);
 collect(x,'final:'+j,null);
 if(N[j+1]?.kind!=='deltas')continue;
 const r=delta(Buffer.from(N[j+1].body),{bytes,parsed:x},X,(g,live)=>collect({...x,nodes:[...live.values()]},g.id,g.to));
 if(r.error||Object.keys(r.mismatch??{}).length)throw Error(JSON.stringify({error:r.error,mismatch:r.mismatch}));
}
const later=OUT.find(q=>q.id===8175),before=OUT.find(q=>q.id===8197);
assert(later&&before&&later.prior===8197&&OUT.length===2);
assert(!before.frames.some(([,groups])=>groups.length));
const frames=later.frames.filter(([,groups])=>groups.length);
assert.equal(frames.length,1);assert.equal(frames[0][0],151568);
const groups=frames[0][1];assert.deepEqual(groups.map(g=>g.face).sort((a,b)=>a-b),[1,1348]);
for(const g of groups){
 assert.equal(g.matched.length,14);assert.equal(new Set(g.matched.map(x=>x.loop)).size,14);
 assert.deepEqual(g.matched.map(x=>x.slot).sort((a,b)=>a-b),Array.from({length:14},(_,i)=>i+1));
 assert(g.matched.every(x=>x.wrongArc>T&&x.wrongLevel>T));
 assert(g.matched.every(x=>x.D===(g.face===1?-A.priorDepth:0)));
}
console.log(JSON.stringify({file:A.file,sketch:A.sketch,priorOwner:A.priorOwner,owner:A.owner,
                            frames:A.frames,priorDepth:A.priorDepth,priorDepthAt:A.priorDepthAt,states:OUT}));
