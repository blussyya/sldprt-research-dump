'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),zlib=require('node:zlib');
const src=path.join(path.resolve(process.argv[2]),'src'),root=path.resolve(process.argv[3]);
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native')),D=require(path.join(src,'display')),G=require(path.join(src,'geom/eval'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const tau=2*Math.PI,mod=(a,b)=>a-b*Math.floor(a/b),wrap=x=>mod(x+1e-6,tau)-1e-6;
const sha=p=>crypto.createHash('sha256').update(p).digest('hex');
const [iShard,nShards]=process.argv.slice(4).map(Number);
for(const [i,file] of fs.readdirSync(path.join(root,'parts')).sort().entries()){
 if(i%nShards!==iShard)continue;
 const b=fs.readFileSync(path.join(root,'parts',file)),hash=sha(b),r={hash};
 let q;
 try{q=P.readBody(b).parsed;}catch(e){console.log(JSON.stringify({...r,error:'body'}));continue;}
 let m,display;
 try{m=N.build(q);display=D.parseSLDPRT(b,zlib.inflateRawSync,zlib.inflateSync).faces;}catch(e){console.log(JSON.stringify({...r,error:'display'}));continue;}
 const byId=new Map();
 for(const edge of m.edges.values())if(edge.curve.type==='circle'&&!edge.v&&edge.displayId!=null){
  const ids=byId.get(edge.displayId)??[];
  ids.push(edge);
  byId.set(edge.displayId,ids);
 }
 const candidates=[];
 let lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity],withBounds=0,labels=0,uniform=0,topology=0;
 for(const df of display){
  if(df.bounds){
   withBounds++;
   lo=lo.map((x,k)=>Math.min(x,df.bounds.min[k]));
   hi=hi.map((x,k)=>Math.max(x,df.bounds.max[k]));
  }
  const L=new Map();
  for(const a of df.edgeAnnotations)if(a.id&&byId.has(a.id)){
   if(!L.has(a.id))L.set(a.id,new Set());
   for(const i of a.vertices)L.get(a.id).add(i);
  }
  for(const [key,I] of L){
   const E=byId.get(key);
   if(E.length!==1)continue;
   const {curve:e}=E[0];
   const A=[],Y=G.cross(e.n,e.x);
   let radMax=0,offCount=0,zmax=0;
   for(const i of I){
    const p=Array.from(df.vertices.slice(i*3,i*3+3),(v,k)=>v-e.c[k]),x=G.dot(p,e.x),y=G.dot(p,Y);
    const delta=Math.abs(Math.hypot(x,y)-e.r);radMax=Math.max(radMax,delta);
    zmax=Math.max(zmax,Math.abs(G.dot(p,e.n)));
    if(delta>1e-7){offCount++;continue;}
    A.push(wrap(Math.atan2(y,x)));
   }
   topology++;
   if(zmax>1e-6)continue;
   A.sort((a,b)=>a-b);
   const U=A.filter((v,k)=>k===0||v-A[k-1]>1e-5),n=U.length;
   if(n<7)continue;
   const max=Math.max(...U.map((x,i)=>Math.abs((i+1<n?U[i+1]:U[0]+tau)-x-tau/n)));
   if(max>1e-5)continue;
   uniform++;
   candidates.push({key,n,radius:e.r,phase:mod(U[0],tau),rounds:I.size,offCount,radMax,zmax});
  }
 }
 const byFace=new Map();
 for(const c of candidates){
  const k=[c.key,c.n].join(':');
  if(!byFace.has(k)||byFace.get(k).offCount>c.offCount)byFace.set(k,c);
 }
 const diagonal=withBounds?Math.hypot(...hi.map((x,i)=>x-lo[i])):null;
 console.log(JSON.stringify({hash,topology,uniform,diagonal,withBounds,displayFaces:display.length,candidates:[...byFace.values()]}));
}
