'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,maps,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},out=[],F=new Map();
const tol=1e-9,cell=4e-9;
function mul(M,v){return [0,3,6].map(i=>G.dot(v,M.slice(i,i+3)));}
function T(M){return [M[0],M[3],M[6],M[1],M[4],M[7],M[2],M[5],M[8]];}
function key(p){return p.map(x=>Math.floor(x/cell));}
function neighbor(k){const out=[];for(const x of [-1,0,1])for(const y of [-1,0,1])for(const z of [-1,0,1])out.push([k[0]+x,k[1]+y,k[2]+z].join(':'));return out;}
function sig(e){return e.join(':');}
for(const r of JSON.parse(fs.readFileSync(report)).rows){
 if(!r.sketchLines.length)continue;
 if(!F.has(r.file))F.set(r.file,new Map());
 if(!F.get(r.file).has(r.stream))F.get(r.file).set(r.stream,[]);
 const M=r.rotation,S=r.translation,Qi=T(M);
 const H=[['colMinus',p=>mul(M,G.sub(p,S))],['colPlus',p=>mul(M,G.add(p,S))],['rowMinus',p=>mul(Qi,G.sub(p,S))],
          ['rowPlus',p=>mul(Qi,G.add(p,S))],['rotationOnly',p=>mul(M,p)],['raw',p=>p],
          ['shiftX',p=>mul(M,G.sub(G.add(p,[1e-6,0,0]),S))]];
 const lookup=new Map();
 for(const [row,pair]of r.sketchLines){
  for(const [name,form]of H){
   const a=pair.map(uv=>form([...uv,0]));
   for(const [u,v]of [a,a.slice().reverse()]){
    const k=sig(key(u));
    if(!lookup.has(k))lookup.set(k,[]);
    lookup.get(k).push({row,name,u,v});
   }
  }
 }
 F.get(r.file).get(r.stream).push({file:r.file,code:r.code,stream:r.stream,pose:r.pose,owner:r.owner,
  lines:r.sketchLines.length,partitions:0,states:0,lookup,matches:{}});
}
function examine(model, rows, state){
 let M;
 try{M=build(model);}catch(e){return;}
 const N=new Map(model.nodes.map(n=>[n.index,n])),attrs=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const def=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['EDGE_ID_2001','FACE_ID_2001'].includes(def))continue;
  const owner=N.get(n.values.owner);
  if(!owner)continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(!attrs.has(owner.values.node_id))attrs.set(owner.values.node_id,[]);
  attrs.get(owner.values.node_id).push(v);
 }
 const W=new Map(),Topology=new Map();
 for(const f of M.faces)for(const l of f.loops)for(const c of l.coedges){
  if(!W.has(c.edge))W.set(c.edge,new Set());
  if(!Topology.has(c.edge))Topology.set(c.edge,[]);
  Topology.get(c.edge).push([f.body,f.id]);
  for(const v of attrs.get(f.id)??[])if(Number.isFinite(v[1]))W.get(c.edge).add(v[1]);
 }
 for(const row of rows)row.states++;
 for(const [ix,e]of M.edges){
  if((e.curve.type==='trimmed'?e.curve.basis:e.curve).type!=='line'||e.v?.length!==2)continue;
  const u=M.vertices.get(e.v[0])?.p,v=M.vertices.get(e.v[1])?.p;
  if(!u||!v)continue;
  const keys=neighbor(key(u));
  for(const row of rows)for(const k of keys)for(const q of row.lookup.get(k)??[]){
   const error=Math.max(G.dist(q.u,u),G.dist(q.v,v));
   if(error>tol)continue;
   if(!row.matches[q.name])row.matches[q.name]={};
   if(!row.matches[q.name][q.row])row.matches[q.name][q.row]={occurrences:0, best:Infinity, owningFaces:new Set(), sameOwner:0,byBody:new Set(),byFace:new Set()};
   const R=row.matches[q.name][q.row];
   R.occurrences++;R.best=Math.min(error,R.best);
   const owners=W.get(ix)??new Set();
   if(owners.has(row.owner?.[0]))R.sameOwner++;
   for(const o of owners)R.owningFaces.add(o);
   for(const [b,f]of Topology.get(ix)??[]){
    R.byBody.add([...state,b].join(':'));
    R.byFace.add([...state,b,f].join(':'));
   }
  }
 }
}
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n))continue;
 const b=fs.readFileSync(p.join(root,n)),h=createHash('sha256').update(b).digest('hex'),W=F.get(h);
 if(!W)continue;
 F.delete(h);
 const S=P.streams(b,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 for(const [i,rows]of W){
  const name=m.streams.find(s=>s.id===i).name.replace(/ResolvedFeatures$/,'Partition'),span=S[name];
  out.push(...rows);
  if(!span)continue;
  const blocks=P.sections(span,0,codec).out;
  for(const [j,s]of blocks.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),x=X.parse(bytes,true);
   if(x.error)continue;
   for(const q of rows)q.partitions++;
   examine(x,rows,[j,null]);
   const next=blocks[j+1];
   if(next?.kind==='deltas')delta(Buffer.from(next.body),{bytes,parsed:x},X,(g,L)=>examine({...x,nodes:[...L.values()]},rows,[j,g.id]));
  }
 }
}
if(F.size)throw Error('missing expected files');
for(const r of out){
 delete r.lookup;
 for(const [form, matches]of Object.entries(r.matches)){
  const byBody=new Map(),byFace=new Map();
  for(const w of Object.values(matches)){
   for(const id of w.byBody)byBody.set(id,(byBody.get(id)??0)+1);
   for(const id of w.byFace)byFace.set(id,(byFace.get(id)??0)+1);
   delete w.byBody;
   delete w.byFace;
  }
  if(!r.nativeGroups)r.nativeGroups={};
  r.nativeGroups[form]={
   largestSameStateAndBody:Math.max(0,...byBody.values()),
   largestSameStateAndFace:Math.max(0,...byFace.values()),
   bodiesWithEveryLine:[...byBody.values()].filter(x=>x===r.lines).length,
   facesWithEveryLine:[...byFace.values()].filter(x=>x===r.lines).length,
  };
 }
}
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.pose-b.pose),
 (_k,v)=>v instanceof Set?[...v].sort((a,b)=>a-b):v,null,1));
