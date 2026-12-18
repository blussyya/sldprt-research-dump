'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto'),zip=require('node:zlib');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(s=>p.resolve(s));
const src=require('../EXP885/checked-imported-datums.json');
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const {dot,dist,add,mul,sub}=G,T=1e-9,states=[];
const interested=new Set([1163,1141,450,405]);
const pair=(a,b)=>Math.min(Math.max(dist(a[0],b[0]),dist(a[1],b[1])),Math.max(dist(a[0],b[1]),dist(a[1],b[0])));

function faces(M,f){
 const rows=[];
 if(f.surface.type!=='plane')return null;
 for(const l of f.loops){
  const loop=[];
  for(const c of l.coedges){
   const e=M.edges.get(c.edge),v=e.curve;
   if(!e.v||e.v.some(k=>!M.vertices.has(k)))return null;
   const points=e.v.map(k=>M.vertices.get(k).p),sample=[];
   let typed=null;
   if(v.type==='line'){
    const diff=G.sub(points[1],points[0]);
    if(G.norm(G.cross(diff,v.d))>T)return null;
   }else if(v.type==='trimmed'&&v.basis.type==='line'){
    if(!Number.isFinite(v.t0)||!Number.isFinite(v.t1)||Math.abs(v.t1-v.t0)<=T)return null;
    for(let i=0;i<=4;i++)sample.push(G.curvePoint(v,v.t0+(v.t1-v.t0)*i/4));
    const d=pair([sample[0],sample[4]],points);
    assert(d<T);
    typed={interval:[v.t0,v.t1],basisSense:v.basisSense,endpointError:d};
   } else return null;
   loop.push({edge:c.edge,sample,points,typed});
  }
  rows.push(loop);
 }
 return {id:f.id,n:f.surface.n,x:f.surface.x,origin:f.surface.p,loops:rows,body:f.body};
}

function compare(a,b,shift){
 if(Math.abs(Math.abs(dot(a.n,b.n))-1)>1e-12||a.loops.length!==b.loops.length)return null;
 const plane=Math.abs(dot(sub(add(a.origin,shift),b.origin),a.n));
 if(plane>T)return null;
 const target=new Set(b.loops.keys()),error=[];
 const one=(a,b)=>{
  if(!!a.typed!==!!b.typed)return null;
  const endpointError=pair(a.points.map(p=>add(p,shift)),b.points);
  if(endpointError>T)return null;
  const s=[a.edge,b.edge,endpointError];
  if(a.typed){
   const c=a.sample.map(p=>add(p,shift)),rev=b.sample.slice().reverse();
   const e=Math.min(Math.max(...c.map((p,j)=>dist(p,b.sample[j]))),Math.max(...c.map((p,j)=>dist(p,rev[j]))));
   const span=Math.abs(Math.abs(a.typed.interval[1]-a.typed.interval[0])-Math.abs(b.typed.interval[1]-b.typed.interval[0]));
   if(e>T||span>T)return null;
   s.push({sampleError:e,spanError:span,intervalEqual:a.typed.interval.every((v,i)=>Object.is(v,b.typed.interval[i])),
           endpointToEvaluation:[a.typed.endpointError,b.typed.endpointError]});
  }
  return s;
 };
 function match(A,B){
  if(A.length!==B.length)return null;
  const n=A.length;
  for(const d of [1,-1])for(let j=0;j<n;j++){
   const E=A.map((a,i)=>one(a,B[(n+j+d*i)%n]));
   if(E.every(e=>e!==null))return E;
  }
 }
 for(const L of a.loops){
  let good=false;
  for(const i of target){
   const E=match(L,b.loops[i]);
   if(!E)continue;
   target.delete(i);good=true;error.push(...E);break;
  }
  if(!good)return null;
 }
 return {plane,edges:error};
}

function rawStream(raw,map,id){
 const list=[];
 for(const [a,b,k,m,n] of map.spans){
  if(m!==id)continue;
  if(k==='deflate')list.push([0,zip.inflateRawSync(raw.subarray(a,b))]);
  else if(k==='stream'||k==='miniStream')list.push([n,raw.subarray(a,b)]);
 }
 return Buffer.concat(list.sort((a,b)=>a[0]-b[0]).map(a=>a[1]));
}

for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(raw).digest('hex');
 if(h!==src.archive.file)continue;
 const A=P.streams(raw),R=A['Contents/Config-0-ResolvedFeatures'];
 const map=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 assert(rawStream(raw,map,src.archive.stream).equals(R));
 const cache=src.checked.map(q=>{
  const x=P.sections(R,q.cacheAt).out[0],n=XT.parse(x.body,true);
  assert(!n.error&&topology(n).errors.length===0);
  const M=build(n);
  assert.equal(M.faces.length,1);
  const f=faces(M,M.faces[0]);assert(f);
  return {...f,offset:q.cacheAt};
 });
 assert.equal(cache.length,14);
 const S=P.sections(A['Contents/Config-0-Partition'],0).out,bytes=Buffer.from(S[0].body),parsed=XT.parse(bytes,true);
 const inspect=(X,state)=>{
  const M=build(X),N=new Map(X.nodes.map(n=>[n.index,n])),attrs=new Map();
  for(const n of X.nodes.filter(n=>n.type===81)){
   const k=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
   if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
   const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(v.length!==1)continue;
   if(!attrs.has(n.values.owner))attrs.set(n.values.owner,{});
   attrs.get(n.values.owner)[k]=v[0];
  }
  const owned=M.faces.filter(f=>attrs.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID===43);
  if(!interested.has(state)){
   assert.equal(owned.length,0);
   return;
  }
  assert.equal(owned.length,14);
  const pool=owned.map(f=>faces(M,f));
  assert(pool.every(Boolean));
  const used=new Set();
  const rows=cache.map(a=>{
   const H=[];
   for(const b of pool){
    const verify=compare(a,b,[0,0,0]);
    if(verify)H.push({face:b.id,body:b.body,atom:attrs.get(b.body).ATOM_ID_2001,...verify});
    assert.equal(compare(a,b,mul(a.x,1e-6)),null);
   }
   assert.equal(H.length,1);
   const t=H[0],k=t.body+':'+t.face;
   assert(!used.has(k));used.add(k);
   return {...t,cacheAt:a.offset};
  });
  assert.equal(used.size,14);
  assert.equal(rows.reduce((s,q)=>s+q.edges.filter(x=>x.length===4).length,0),2);
  states.push({state,rows});
 };
 inspect(parsed,'final');
 const d=delta(Buffer.from(S[1].body),{bytes,parsed},XT,(g,L)=>{
  if(interested.has(g.id)||g.id===1185)inspect({...parsed,nodes:[...L.values()]},g.id);
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
 break;
}
assert.equal(states.length,4);
console.log(JSON.stringify({file:src.archive.file,stream:src.archive.stream,states},null,2));
