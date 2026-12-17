'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),zlib=require('node:zlib');
const src=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native')),D=require(path.join(src,'display'));
const mod=(x,n)=>x-n*Math.floor(x/n);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const gcd=(a,b)=>b===0?a:gcd(b,a%b);

function rowStrips(u,v,j0){
 const lengths=Array(v).fill(2*u+2);
 const grid=lengths.flatMap((n,j)=>Array.from({length:n},(_,k)=>[
  mod(Math.ceil(k/2),u),mod(j0-j-(k%2),v)]));
 return {lengths,grid};
}

function diagonalStrips(u,v,j0,limit){
 const orbitCount=gcd(u,v),steps=u*v/orbitCount;
 const blocks=Math.ceil(steps/limit);
 const runs=[steps-(blocks-1)*limit,...Array(blocks-1).fill(limit)];
 const caseLengths=runs.map(n=>2*n+2);
 const grid=[];
 for(let j=0;j<orbitCount;j++){
  for(const [block,n] of caseLengths.entries()){
   const at=-block*limit;
   for(let k=0;k<n;k++)grid.push([
    mod(-j-at-Math.ceil(k/2),u),mod(j0-at-Math.floor(k/2),v)]);
  }
 }
 return {lengths:Array.from({length:orbitCount},()=>caseLengths).flat(),grid};
}

function assertOrder(F,grid,pred){
 const exact=(a,b)=>a[0]===b[0]&&a[1]===b[1];
 const lengths=pred.lengths.filter((n,i)=>n===F.stripLengths[i]).length;
 const vertices=pred.grid.filter((p,i)=>grid[i]&&exact(p,grid[i])).length;
 const indices=[];
 let off=0;
 for(const len of pred.lengths){
  for(let j=0;j<len-2;j++)indices.push(off+j+(j%2),off+j+1-(j%2),off+j+2);
  off+=len;
 }
 const actual=Array.from(F.triangleIndices);
 let triples=0,sequence=0;
 for(let i=0;i<indices.length&&i<actual.length;i+=3){
  const p=indices.slice(i,i+3).map(j=>pred.grid[j].join(':'));
  const q=actual.slice(i,i+3).map(j=>grid[j].join(':'));
  if(p.every((v,k)=>v===q[k]))sequence++;
  if(p.slice().sort().every((v,k)=>v===q.slice().sort()[k]))triples++;
 }
 return {lengths,vertices,triples,sequence,
         predictedLengths:pred.lengths.length,predictedVertices:pred.grid.length};
}

for(const f of process.argv.slice(3)){
 const b=fs.readFileSync(f),p=P.readBody(b),m=N.build(p.parsed);
 const h=crypto.createHash('sha256').update(b).digest('hex');
 const [F]=D.parseSLDPRT(b,zlib.inflateRawSync,zlib.inflateSync).faces;
 const [n]=m.faces;
 const s=n.surface;
 if(s.type!=='torus'||m.faces.length!==1||n.loops.some(r=>r.coedges.length))throw Error('Expected untrimmed torus');
 const Y=cross(s.a,s.x),U=74,V=40,tau=2*Math.PI;
 const grid=Array.from({length:F.vertexCount},(_,i)=>{
  const x=Array.from(F.vertices.slice(3*i,3*i+3),(t,k)=>t-s.c[k]);
  const j=dot(x,Y),k=dot(x,s.x),v=dot(x,s.a);
  return [mod(Math.round(Math.atan2(j,k)*U/tau),U),mod(Math.round(Math.atan2(v,Math.hypot(j,k)-s.R)*V/tau),V)];
 });
 const row=rowStrips(U,V,V/2),helical=diagonalStrips(U,V,12,128);
 const test={row:assertOrder(F,grid,row),helical:assertOrder(F,grid,helical),
             shiftedRow:assertOrder(F,grid,rowStrips(U,V,V/2+1)),
             shiftedHelical:assertOrder(F,grid,diagonalStrips(U,V,13,128))};
 console.log(JSON.stringify({h,schema:p.parsed.header.schema,uniqueGridPositions:new Set(grid.map(x=>x.join(':'))).size,
   actualLengths:F.stripLengths.length,actualPositions:F.vertexCount,actualTriangles:F.triangleIndices.length/3,test}));
}
