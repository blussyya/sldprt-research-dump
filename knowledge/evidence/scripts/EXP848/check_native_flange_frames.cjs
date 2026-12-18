'use strict';

// EXP-848. Join each archived frame to an earlier plate edge before comparing the bend.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const archive=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_edge_flange_frames.py'),root,maps,'--native']));
const targets=new Map(archive.map(q=>[q.file,q]));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const {topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {dot,dist,mul,add,sub,norm}=G,T=1e-9;
const results=[];
const outnormal=f=>mul(f.surface.n,f.sameSense?1:-1);

function collect(X){
 assert.deepEqual(topology(X).errors,[]);
 const M=build(X),N=new Map(X.nodes.map(n=>[n.index,n])),attrs=new Map();
 for(const n of X.nodes.filter(v=>v.type===81)){
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(tag))continue;
  const q=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(q.length!==1)continue;
  if(!attrs.has(n.values.owner))attrs.set(n.values.owner,{});
  attrs.get(n.values.owner)[tag]=q[0];
 }
 const edgeFaces=new Map();
 for(const f of M.faces)for(const l of f.loops)for(const c of l.coedges){
  if(!edgeFaces.has(c.edge))edgeFaces.set(c.edge,new Map());
  edgeFaces.get(c.edge).set(f.id,f);
 }
 return {M,attrs,edgeFaces};
}
function earlier(source,body,U,V,C){
 const M=source.M;
 const found=[];
 for(const [k,e] of M.edges){
  if(e.curve.type!=='line'||!e.v||e.v.some(a=>!M.vertices.has(a)))continue;
  const faces=[...(source.edgeFaces.get(k)?.values()??[])];
  if(faces.length!==2||faces.some(f=>f.body!==body||f.surface.type!=='plane'))continue;
  const ends=e.v.map(a=>M.vertices.get(a).p),centre=mul(add(...ends),.5),d=dist(centre,C);
  if(d>T)continue;
  const a=faces.find(f=>dist(outnormal(f),U)<=1e-12),b=faces.find(f=>dist(outnormal(f),V)<=1e-12);
  if(!a||!b||a===b)continue;
  const y=M.faces.filter(f=>f.body===body&&f.surface.type==='plane'&&dist(outnormal(f),mul(V,-1))<=1e-12)
    .map(f=>[f.id,dot(sub(C,f.surface.p),V)]).filter(([,v])=>v>0&&v<.01);
  assert(y.length);
  y.sort((a,b)=>a[1]-b[1]);
  found.push({id:k,faces:[a.id,b.id],thick:y[0],midpoint:d,ends});
 }
 return found;
}
function cylinders(stock,body,axis,centre,inner,outer){
 const out=[];
 for(const f of stock.M.faces){
  const s=f.surface;
  if(f.body!==body||s.type!=='cylinder'||Math.abs(Math.abs(dot(s.a,axis))-1)>1e-12)continue;
  if(Math.min(Math.abs(s.r-inner),Math.abs(s.r-outer))>T)continue;
  const dq=sub(s.p,centre),off=norm(sub(dq,mul(axis,dot(dq,axis))));
  if(off>T)continue;
  const v=new Set(f.loops.flatMap(l=>l.coedges.flatMap(c=>stock.M.edges.get(c.edge).v??[])).filter(k=>stock.M.vertices.has(k)));
  const t=[...v].map(k=>dot(sub(stock.M.vertices.get(k).p,centre),axis));
  out.push([f.id,s.r,off,v.size,t.length?Math.min(...t):null,t.length?Math.max(...t):null]);
 }
 return out.sort((a,b)=>a[1]-b[1]);
}
function compare(Q,J,K){
 const old=[...J.attrs].filter(([,a])=>a.LAST_BODY_MODIFYING_FEATURE_ID===Q.prior[1]);
 const now=[...K.attrs].filter(([,a])=>a.LAST_BODY_MODIFYING_FEATURE_ID===Q.modifier&&a.ATOM_ID_2001===Q.after[1]);
 assert.equal(old.length,1);assert.equal(now.length,1);
 const [a,aa]=old[0],[b,bb]=now[0],r=Q.archivedRadius[1],result=[];
 for(const row of Q.rows){
  const {start,atom}=row,[U,V,A,B,C]=row.xyz;
  assert.equal(aa.ATOM_ID_2001,atom);
  const matches=earlier(J,a,U,V,C);
  assert.equal(matches.length,1);
  assert.equal(earlier(J,a,U,V,add(C,mul(U,1e-6))).length,0);
  assert.equal(earlier(J,a,mul(U,-1),V,C).length,0);
  assert.equal(earlier(K,b,U,V,C).length,0);
  const q=matches[0],thickness=q.thick[1],R=r+thickness;
  const P0=add(C,mul(V,-thickness/10)),pointError=dist(P0,A);
  assert(pointError<1e-15);
  assert(dist(add(C,mul(V,thickness/10)),A)>1e-6);
  const l=dot(sub(C,B),U);
  assert(l>0&&dist(add(C,mul(U,-l)),B)<1e-15);
  const D=G.unit(sub(q.ends[1],q.ends[0])),offset=Q.save===12000?-R:r;
  const c=add(add(C,mul(U,-R)),mul(V,offset));
  const good=cylinders(K,b,D,c,r,R);
  assert.equal(good.length,2);
  assert(Math.abs(good[0][1]-r)<T&&Math.abs(good[1][1]-R)<T);
  function count(stock,body,u,v){
   return cylinders(stock,body,D,add(add(C,mul(U,u)),mul(V,v)),r,R).length;
  }
  const controls=[count(J,a,-R,offset),count(K,b,R,offset),count(K,b,-R,-offset),count(K,b,-r,offset)];
  assert.deepEqual(controls,[0,0,0,0]);
  const priorHalf=dist(...q.ends)/2;
  result.push({start,oldEdge:q.id,adjacentFaces:q.faces,thicknessFace:q.thick[0],thickness,
   earlierLength:priorHalf*2,midpointError:q.midpoint,inwardPointError:pointError,
   sideDistance:l,axisDistances:[-R,offset],cylinders:good,controls});
 }
 return {file:Q.file,save:Q.save,earlier:{state:Q.prior[0],body:a,atom:aa.ATOM_ID_2001,owner:Q.prior[1]},
         later:{state:Q.after[0],body:b,atom:bb.ATOM_ID_2001,owner:Q.modifier},rows:result};
}
for(const folder of ['test files original','test files new','test files online']){
 const d=p.join(root,folder);
 for(const f of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(d,f)),h=createHash('sha256').update(raw).digest('hex'),Q=targets.get(h);
  if(!Q)continue;
  targets.delete(h);
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  const k=M.streams[Q.stream].name.replace(/-ResolvedFeatures$/,'-Partition'),A=P.streams(raw);
  const ptn=P.sections(A[k],0),states=new Map();
  for(const [j,s] of ptn.out.entries()){
   if(s.kind!=='partition'||ptn.out[j+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
   assert(!parsed.error);
   const q=delta(Buffer.from(ptn.out[j+1].body),{bytes,parsed},XT,(g,live)=>{
    if(g.id===Q.prior[0]||g.id===Q.after[0])states.set(g.id,collect({...parsed,nodes:[...live.values()]}));
   });
   assert(!q.error&&!Object.keys(q.mismatch??{}).length);
  }
  assert.equal(states.size,2);
  results.push(compare(Q,states.get(Q.prior[0]),states.get(Q.after[0])));
 }
}
assert.equal(targets.size,0);
console.log(JSON.stringify(results.sort((a,b)=>a.file.localeCompare(b.file))));
