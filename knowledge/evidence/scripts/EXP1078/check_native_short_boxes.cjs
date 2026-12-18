'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [reader,root,maps,report]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const {topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync},F=new Map(),summary=[];
for(const r of JSON.parse(fs.readFileSync(report))){
 if(!F.has(r.file))F.set(r.file,new Map());
 F.get(r.file).set(r.stream,r);
}
const T=1e-9,N=1e-11,L=Math.hypot,tau=2*Math.PI;
const {dot,sub,cross}=G;
const near=(a,b)=>G.dist(a,b)<=T;
const mod=x=>((x%tau)+tau)%tau;
const ext=(o,v)=>{for(let i=0;i<3;i++){o.min[i]=Math.min(o.min[i],v[i]);o.max[i]=Math.max(o.max[i],v[i]);}};
const fresh=()=>({min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity]});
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
function extent(X0, Q, state){
 if(topology(X0).errors.length)return;
 let M;
 try{M=build(X0);}catch(e){return;}
 const hits=[],B=new Map(),fbo=[],N=new Map(X0.nodes.map(n=>[n.index,n])),labels=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','FACE_ID_2001'].includes(key))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(!labels.has(n.values.owner))labels.set(n.values.owner,{});
  labels.get(n.values.owner)[key]=v;
 }
 const types=new Map();
 for(const f of M.faces){
  if(!B.has(f.body))B.set(f.body,new Set());
  if(!types.has(f.body))types.set(f.body,new Set());
  types.get(f.body).add(f.surface.type);
  for(const e of f.loops.flatMap(l=>l.coedges.map(u=>u.edge)))B.get(f.body).add(e);
 }
 const allowed=new Set(['plane','cylinder','cone']);
 for(const [id,E]of B){
  if([...types.get(id)].some(t=>!allowed.has(t)))continue;
  const bounds=fresh();
  if(!E.size||[...E].some(e=>!extendEdge(bounds,M,M.edges.get(e))))continue;
  const bx=sum(bounds);
  if(bx)fbo.push(['body',id,id,bx]);
 }
 for(const q of Q.rows){
  q.states=(q.states??0)+1;
  const [x,y,z,d]=q.values;
  const c=[x,y,z];
  for(const [kind,id,body,v]of fbo){
   const [from,diag,span]=v;
   if(Math.max(G.dist(c,from),Math.abs(d-span))<=1e-9)q.longestSide=(q.longestSide??0)+1;
   const err=Math.max(G.dist(c,from),Math.abs(d-diag));
   if(q.minimum===undefined||err<q.minimum)q.minimum=err;
   if(err<=1e-9){
    if(!q.matches)q.matches=[];
    q.matches.push([state,kind,id,body,labels.get(body)?.ATOM_ID_2001?.[0]??null,
      labels.get(body)?.LAST_BODY_MODIFYING_FEATURE_ID?.[0]??null,err]);
   }
   if(Math.max(G.dist([x+1e-6,y,z],from),Math.abs(d-diag))<=1e-9)q.shiftedCenters=(q.shiftedCenters??0)+1;
  }
 }
}
for(const n of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(n))continue;
 const b=fs.readFileSync(p.join(root,n)),h=createHash('sha256').update(b).digest('hex'),W=F.get(h);
 if(!W)continue;
 F.delete(h);
 const S=P.streams(b,codec),m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
 for(const [i,Q]of W){
  const name=m.streams.find(s=>s.id===i).name.replace(/ResolvedFeatures$/,'Partition'),span=S[name];
  summary.push(Q);
  if(!span)continue;
  const blocks=P.sections(span,0,codec).out;
  for(const [j,s]of blocks.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),x=X.parse(bytes,true);
   if(x.error)continue;
   extent(x,Q,[j,null]);
   const next=blocks[j+1];
   if(next?.kind==='deltas')delta(Buffer.from(next.body),{bytes,parsed:x},X,(g,L)=>extent({...x,nodes:[...L.values()]},Q,[j,g.id]));
  }
 }
}
if(F.size)throw Error('missing expected files');
for(const o of summary)for(const q of o.rows)delete q.values;
console.log(JSON.stringify(summary.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,1));
