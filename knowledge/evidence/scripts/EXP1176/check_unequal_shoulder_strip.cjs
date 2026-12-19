'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,source,charts,grids,observed]=process.argv.slice(2).map(x=>p.resolve(x));
const G=require(reader+'/src/geom/eval'),D=require(reader+'/src/display');
const tau=Math.PI*2, dv=new DataView(new ArrayBuffer(4)), W=new Map();
const K=q=>[q.file,q.stream,q.at].join(':');
const chartsBy=new Map(JSON.parse(fs.readFileSync(charts)).report.filter(r=>r.matches.length===1).map(r=>[K(r),r.matches[0].privateRingChart]));
const src=new Map(JSON.parse(fs.readFileSync(source)).rows.map(q=>[K(q),q]));
const seen=new Map(JSON.parse(fs.readFileSync(grids)).rows.filter(r=>r.tests.length===1).map(r=>[K(r),r.tests[0]]));
for(const q of JSON.parse(fs.readFileSync(observed)).out){
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({...q,src:src.get(K(q)),chart:chartsBy.get(K(q)),displayIndex:seen.get(K(q)).displayIndex});
}
const f32=x=>{dv.setFloat32(0,x,true);return dv.getUint32(0,true);};
const same=(a,b)=>a.every((x,i)=>f32(x)===f32(b[i]));
const wrap=(x,n)=>(x%n+n)%n;
const vector=(x,n,j,N)=>{
 const a=wrap(j,N)*tau/N;
 return G.add(G.mul(x,Math.cos(a)),G.mul(G.cross(n,x),Math.sin(a)));
};
function radial(q,i,k,basis,radii){
 const z=i===0?q.chart.inner[0]:q.chart.outer[0],x=G.unit(basis==='ring'?z.x:q.chart.planeX);
 const c=radii==='native'?z.center:q.src.center,r=radii==='native'?z.radius:i===0?q.src.inner:q.src.outer;
 return G.add(c,G.mul(vector(x,q.src.normal,k,i===0?q.n:q.outerN),r));
}
function outerStart(q,innerStart,basis){
 const xI=G.unit(basis==='ring'?q.chart.inner[0].x:q.chart.planeX),xO=G.unit(basis==='ring'?q.chart.outer[0].x:q.chart.planeX);
 const v=vector(xI,q.src.normal,innerStart,q.n),phase=wrap(Math.atan2(G.dot(v,G.cross(q.src.normal,xO)),G.dot(v,xO)),tau);
 return wrap(Math.floor(phase*q.outerN/tau+1e-10)-1,q.outerN);
}
function evaluate(q,F,basis,radii,inner,n,forcedOuter){
 const outer=forcedOuter??outerStart(q,inner,basis);
 const choices=[];
 if(n===q.n+1){
  choices.push([1,outer]);
  for(let j=0;j<=q.n;j++)choices.push([1,outer+1+j],[0,inner+j]);
 }else for(let j=0;j<=q.n;j++)choices.push([0,inner+j],[1,outer+j]);
 const Q={...q,outerN:n},coords=choices.map(([i,k])=>radial(Q,i,k,basis,radii));
 const V=Array.from({length:F.vertices.length/3},(_,i)=>Array.from(F.vertices.slice(3*i,3*i+3)));
 const t=[];
 for(let j=2;j<coords.length;j++)t.push(j%2===0?[j-2,j-1,j]:[j-1,j-2,j]);
 let hits=0;
 for(const [k,tri]of t.entries()){
  const A=Array.from(F.triangleIndices.slice(3*k,3*k+3),i=>V[i]);
  if(A.length===3&&tri.every((a,j)=>same(coords[a],A[j])))hits++;
 }
 return {innerStart:inner,outerStart:outer,triangleHits:hits,vMatches:coords.reduce((k,r,i)=>k+(V[i]&&same(r,V[i])?1:0),0),
  exact:hits===F.triangleIndices.length/3&&t.length===F.triangleIndices.length/3,
  nativeBoundsAligned:coords.length===V.length};
}
const rows=[];
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(b).digest('hex').slice(0,8),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const S=D.parseSLDPRT(b,z.inflateRawSync,z.inflateSync);
 for(const q of Q){
  const F=S.faces[q.displayIndex],I=q.rows.find(r=>r[0]===0)[1],O=q.rows.find(r=>r[0]===1)[1];
  const tests={};
  for(const radii of ['native','archive'])
  for(const basis of ['ring','plane']){
   const k=radii+'.'+basis;
   tests[k+'.oneMeasuredStart']=evaluate(q,F,basis,radii,I,q.outerN);
   tests[k+'.bothMeasuredStarts']=evaluate(q,F,basis,radii,I,q.outerN,O);
   tests[k+'.measuredCountOnly']=evaluate(q,F,basis,radii,0,q.outerN);
   tests[k+'.forcedEqualCounts']=evaluate(q,F,basis,radii,I,q.n);
  }
  rows.push({file:h,stream:q.stream,slot:q.slot,at:q.at,diagonalTests:tests,observedOuter:O,observedInner:I,
      innerCount:q.n,outerCount:q.outerN,triangles:F.triangleIndices.length/3});
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(rows,null,1));
