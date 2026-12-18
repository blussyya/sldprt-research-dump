'use strict';
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const [stepPath,reader]=process.argv.slice(2).map(x=>path.resolve(x));
const {readBrep}=require(path.join(reader,'src/step/read.js'));
const raw=fs.readFileSync(stepPath);
const sha=createHash('sha256').update(raw).digest('hex');
if(sha!=='2ede7680427a4fa01cd11957a93a2b36eb6b6de9da1272f1057412877d4fdde6')
 throw Error('wrong paired STEP');
if(!raw.subarray(0,2048).includes(Buffer.from('SwSTEP 2.0')))throw Error('missing SolidWorks STEP identifier');
const m=readBrep(raw.toString('ascii'));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((v,x,j)=>v+x*b[j],0);
const minus=(a,b)=>a.map((v,k)=>v-b[k]);
const faces=m.faces.map(f=>{
 const s=f.surface,type=s.type==='plane'?50:s.type==='cylinder'?51:null;
 if(type===null)throw Error('unexpected STEP surface');
 const L=f.loops.map(l=>l.coedges.map(e=>{
  const g=m.edges.get(e.edge),C=g.curve;
  const [a,b]=g.v.map(i=>m.vertices.get(i).p);
  if(C.type==='line')return [a,b,30,null,g.id,null,null];
  if(C.type!=='circle')throw Error('unexpected STEP trim curve');
  const Y=cross(C.n,C.x);
  const param=p=>{
   const v=minus(p,C.c);
   return Math.atan2(dot(v,Y),dot(v,C.x));
  };
  const at=param(a), angle=param(b)-at;
  const dir=g.sameSense?1:-1;
  const span=(dir*angle+2*Math.PI)%(2*Math.PI);
  const t=at+dir*span/2;
  const mid=C.c.map((v,k)=>v+C.r*(C.x[k]*Math.cos(t)+Y[k]*Math.sin(t)));
  return [a,b,31,C.r,g.id,span,mid,C.c,C.n];
 }));
 return [f.id,type,s.p,s.n??s.a,s.r??null,L];
});
console.log(JSON.stringify([sha,faces]));
