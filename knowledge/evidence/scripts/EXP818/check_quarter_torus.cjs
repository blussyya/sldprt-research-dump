'use strict';

// EXP-818. Compare both quarter-torus grids without the two disk caps.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto');
const [reader,...files]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),N=require(p.join(reader,'src/brep/native')),D=require(p.join(reader,'src/display'));
const T=1e-5,TAU=Math.PI*2;
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const wrap=x=>x-Math.floor((x+1e-7)/TAU)*TAU;
const distinct=V=>V.sort((a,b)=>a-b).filter((v,i,q)=>!i||v-q[i-1]>T);
const mod=(i,n)=>(i%n+n)%n;
function recurrence(n,c,s,d){
 const dc=Math.cos(d),ds=Math.sin(d);
 return Array.from({length:n},()=>{const p=[c,s];[c,s]=[c*dc-s*ds,s*dc+c*ds];return p;});
}
for(const f of files){
 const raw=fs.readFileSync(f),n=N.build(P.readBody(raw).parsed),d=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
 const native=n.faces.find(f=>f.surface.type==='torus'),S=native.surface;
 const end=native.loops.flatMap(l=>l.coedges.map(c=>n.edges.get(c.edge)));
 const Ids=new Set(end.map(e=>e.displayId));
 const matches=d.faces.filter(f=>f.surface?.faceId===native.displayId||(
    Ids.size===new Set(f.edgeAnnotations.filter(x=>x.id).map(x=>x.id)).size&&f.edgeAnnotations.filter(x=>x.id).every(x=>Ids.has(x.id))));
 if(matches.length!==1)throw Error('missing unique toroidal display face');
 const [F]=matches;
 const X=S.x,A=S.a,Y=cross(A,X),ran=end.map(e=>e.curve).map(C=>{
  const v=sub(C.c,S.c),r=[dot(v,X),dot(v,Y)];return {r:r.map(x=>x/S.R),u:Math.atan2(r[1],r[0]),C};
 }).sort((a,b)=>a.u-b.u);
 const V=[];
 for(let i=0;i<F.vertexCount;i++){
  const a=Array.from(F.vertices.slice(i*3,i*3+3)),v=sub(a,S.c),x=dot(v,X),y=dot(v,Y),h=dot(v,A),R=Math.hypot(x,y);
  const u=Math.atan2(y,x),phi=wrap(Math.atan2(h,R-S.R)),e=Math.abs(Math.hypot(h,R-S.R)-S.r);
  V.push({a,u,v:phi,e,edge:Math.abs(u-ran[0].u)<T?0:Math.abs(u-ran[1].u)<T?1:null});
 }
 const core=V.filter(q=>q.edge===null&&q.e<=1e-9);
 const M=distinct(core.map(v=>v.u)).length+1,K=distinct(core.map(v=>v.v)).length;
 const unique=new Map();
 for(const q of V){
  const i=Math.round((q.u-ran[0].u)*M/(ran[1].u-ran[0].u));
  let j=mod(Math.round((q.v+Math.PI)*K/TAU),K);
  if(q.edge!==null&&Math.abs(q.v)<T&&K%2)j=-1;
  q.i=i;q.j=j;
  const key=[i,j].join(':');
  if(unique.has(key)&&unique.get(key).a.some((v,k)=>v!==q.a[k]))throw Error('conflicting saved grid address');
  unique.set(key,q);
 }
 const step=(ran[1].u-ran[0].u)/M;
 const rawU={
   from0:recurrence(M+1,1,0,step),
   seededPhase:recurrence(M+1,...ran[0].r,step),
   direct:Array.from({length:M+1},(_,i)=>[Math.cos(ran[0].u+step*i),Math.sin(ran[0].u+step*i)]),
   postPhase:recurrence(M+1,1,0,step).map(([c,s])=>[c*ran[0].r[0]-s*ran[0].r[1],s*ran[0].r[0]+c*ran[0].r[1]]),
 };
 const rawV={rot:recurrence(K,-1,Math.sin(-Math.PI),TAU/K),
             direct:Array.from({length:K},(_,j)=>[Math.cos(-Math.PI+j*TAU/K),Math.sin(-Math.PI+j*TAU/K)])};
 function evaluate(q,U,Z,rims){
  const {i,j,edge}=q;
  const [ct,st]=j===-1?[Math.cos(ran[edge].u),Math.sin(ran[edge].u)]:edge!==null&&rims?ran[edge].r:U[i];
  const [cv,sv]=j===-1?[1,edge===0?0:Math.sin(TAU)]:Z[j],rho=S.R+S.r*cv;
  return S.c.map((x,k)=>x+(X[k]*ct+Y[k]*st)*rho + A[k]*(S.r*sv));
 }
 if(K%2!==1||unique.size!==(M+1)*K+2)throw Error('expected a full odd grid and one extra point at each rim');
 const variants=[];
 for(const [ux,U] of Object.entries(rawU))for(const [vx,Z] of Object.entries(rawV))for(const rim of [false,true]){
  let ic=0,ir=0,extra=0,rawHit=0;
  const pmax=[0,0];
  for(const [key,q] of unique){
   const e=Math.hypot(...evaluate(q,U,Z,rim).map((v,k)=>Math.fround(v)-q.a[k]));
   if(!e){
    if(q.j===-1)extra++;
    else if(q.edge===null)ic++;else ir++;
   }
   const h=q.edge===null?0:1;
   pmax[h]=Math.max(pmax[h],e);
  }
  for(const q of V)rawHit+=evaluate(q,U,Z,rim).every((x,k)=>Math.fround(x)===q.a[k]);
  variants.push([ux,vx,rim,ic,ir,extra,rawHit,pmax]);
 }
 const rawTriangles=new Set(),orderRaw=new Set();
 const sorted=T=>T.map(p=>p.join(':')).sort().join('|');
 const directed=T=>T.map((p,i)=>[p,T[(i+1)%3],T[(i+2)%3]].map(v=>v.join(':')).join('|')).sort()[0];
 for(let k=0;k<F.triangleIndices.length;k+=3){
  const Q=Array.from(F.triangleIndices.slice(k,k+3),j=>[V[j].i,V[j].j]);
  rawTriangles.add(sorted(Q));orderRaw.add(directed(Q));
 }
 const conn=[];
 for(const [m,mode] of [[1,'rising'],[-1,'falling']])for(const fan of [true,false]){
  const expected=new Set(),honor=new Set();
  const sample=recurrence(K,-1,Math.sin(-Math.PI),TAU/K);
  function push(T){
   const H=T.map(([i,j])=>evaluate({i,j,edge:i===0?0:i===M?1:null},rawU.from0,sample,true));
   const a=cross(sub(H[1],H[0]),sub(H[2],H[0]));
   const p=S.c.map((v,k)=>(H[0][k]+H[1][k]+H[2][k])/3-v);
   const ax=dot(p,A),r=p.map((v,k)=>v-ax*A[k]),l=Math.hypot(...r);
   const normal=p.map((v,k)=>v-r[k]*S.R/l);
   if(dot(a,normal)<0)[T[1],T[2]]=[T[2],T[1]];
   expected.add(sorted(T));honor.add(directed(T));
  }
  function add(T){
   for(let k=0;k<3;k++){
    const [i,j]=T[k], [x,y]=T[(k+1)%3];
    if(i===x&&(i===0||i===M)&&Math.min(j,y)===Math.floor(K/2)&&Math.max(j,y)===Math.ceil(K/2)&&K%2){
     const p=[i,-1],c=T[(k+2)%3];
     push([T[k],p,c]);push([p,T[(k+1)%3],c]);return;
    }
   }
   push(T);
  }
  for(let i=0;i<M;i++)for(let j=0;j<K;j++){
   const h=(j+1)%K, a=[i,j], b=[i+1,j],c=[i+1,h],d=[i,h];
   if(fan&&j===Math.floor(K/2)&&(i===0||i===M-1)&&K%2){
    const q=i===0?[i,-1]:[i+1,-1];
    if(i===0){push([q,a,b]);push([q,b,c]);push([q,c,d]);}
    else{push([q,c,d]);push([q,d,a]);push([q,a,b]);}
   }else if(m===1){add([a,b,c]);add([a,c,d]);}
   else{add([a,b,d]);add([b,c,d]);}
  }
  conn.push([mode,fan?'three-triangle fan':'split one triangle',expected.size,[...expected].filter(v=>rawTriangles.has(v)).length,[...honor].filter(v=>orderRaw.has(v)).length]);
 }
 console.log(JSON.stringify({file:crypto.createHash('sha256').update(raw).digest('hex').slice(0,8),M,K,raw:V.length,
    distinct:unique.size,variants,connectivity:conn,savedTriangles:rawTriangles.size}));
}
