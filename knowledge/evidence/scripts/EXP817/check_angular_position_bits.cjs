'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto');
const [reader,...sources]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition'));
const N=require(p.join(reader,'src/brep/native'));
const D=require(p.join(reader,'src/display'));
const TAU=2*Math.PI,T=1e-5,POLE=1e-7;
const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const wrap=x=>x-Math.floor((x+1e-7)/TAU)*TAU;
const ang=x=>[Math.cos(x),Math.sin(x)];
const unique=A=>A.sort((a,b)=>a-b).filter((v,i,s)=>!i||v-s[i-1]>T);

function rotated(n,origin,step){
 let [c,s]=ang(origin);
 const [u,v]=ang(step);
 return Array.from({length:n},()=>{
  const a=[c,s];
  [c,s]=[c*u-s*v,s*u+c*v];
  return a;
 });
}

function addresses(S,F){
 const ring=S.type==='torus',X=S.x,Y=cross(S.a,S.x),A=S.a;
 const rows=Array.from({length:F.vertexCount},(_,i)=>{
  const P=Array.from(F.vertices.slice(3*i,3*i+3)),v=sub(P,S.c),x=dot(v,X),y=dot(v,Y),t=dot(v,A),r=Math.hypot(x,y);
  return {P,u:wrap(Math.atan2(y,x)),v:ring?wrap(Math.atan2(t,r-S.R)):Math.atan2(t,r),pole:!ring&&r<POLE};
 });
 const U=unique(rows.filter(r=>!r.pole).map(q=>q.u)),V=unique(rows.map(q=>q.v));
 const m=U.length,n=V.length;
 if(m<3||n<3||ring&&n%2)return {failure:'unsupported grid size',m,n};
 const du=TAU/m,dv=ring?TAU/n:Math.PI/(n-1),o=ring?0:-Math.PI/2;
 const angularError=Math.max(...U.map((t,i)=>Math.abs(t-i*du)),...V.map((t,i)=>Math.abs(t-o-i*dv)));
 if(angularError>T)return {failure:'grid phase or spacing differs',m,n,angularError};
 const distinct=new Map();
 for(const q of rows){
  q.i=q.pole?0:Math.round(q.u/du);
  q.j=Math.round((q.v-o)/dv);
  if(q.i<0||q.i>=m||q.j<0||q.j>=n)return {failure:'grid index outside inferred range',m,n};
  const k=q.i+':'+q.j,b=distinct.get(k);
  if(b&&b.P.some((v,i)=>v!==q.P[i]))return {failure:'repeated address with a different position',m,n};
  distinct.set(k,q);
 }
 if(distinct.size!==(ring?m*n:m*(n-2)+2))return {failure:'grid has holes',m,n,measured:distinct.size};
 return {m,n,rows,distinct:Array.from(distinct.values()),angularError};
}

function compare(S,G){
 const ring=S.type==='torus', {m,n}=G, du=TAU/m,dv=ring?TAU/n:Math.PI/(n-1),v0=ring?0:-Math.PI/2;
 const U0=Array.from({length:m},(_,i)=>ang(i*du));
 const V0=Array.from({length:n},(_,i)=>ang(v0+i*dv));
 const U=rotated(m,0,du);
 const W=ring?rotated(n,-Math.PI,dv):V0;
 const V=ring?Array.from({length:n},(_,j)=>W[(j+n/2)%n]):W;
 const zero=ring?rotated(n,0,dv):V;
 const reverse=ring?rotated(n,Math.PI,dv):V;
 const plusPi=ring?Array.from({length:n},(_,j)=>reverse[(j+n/2)%n]):reverse;
 const X=S.x,Y=cross(S.a,S.x),A=S.a;

 function score(P,Q,shift=0){
  let distinct=0,raw=0,maxMetres=0;
  const diffs=[0,0,0],mismatchRows=new Set();
  const metric=({i,j,P:target})=>{
   const [ct,st]=P[(i+shift)%m],[cv,sv]=Q[j],r=(ring?S.R:0)+S.r*cv;
   const point=S.c.map((a,k)=>Math.fround(a+(X[k]*ct+Y[k]*st)*r+A[k]*(S.r*sv)));
   const a=target.map((x,k)=>Math.abs(x-point[k]));
   return a;
  };
  for(const q of G.distinct){
   const a=metric(q),e=Math.hypot(...a);
   distinct+=Number(e===0);
   maxMetres=Math.max(e,maxMetres);
   for(const [k,v] of a.entries())diffs[k]+=Number(v!==0);
   if(e)mismatchRows.add(q.j);
  }
  for(const q of G.rows)raw+=Number(metric(q).every(v=>v===0));
  return {distinct,raw,maxMetres,componentMismatches:diffs,mismatchRowCount:mismatchRows.size};
 }

 return {
  direct:score(U0,V0), rotateAzimuthOnly:score(U,V0),
  rotated:score(U,V),shiftedAzimuth:score(U,V,1),
  zeroMeridianSeed:ring?score(U,zero):null,positivePiMeridianSeed:ring?score(U,plusPi):null
 };
}

function* walk(x){
 if(!fs.statSync(x).isDirectory()){
  if(x.toLowerCase().endsWith('.sldprt'))yield x;
  return;
 }
 for(const f of fs.readdirSync(x,{recursive:true}).sort()){
  if(f.toLowerCase().endsWith('.sldprt')&&!f.split(p.sep).includes('not-a-part'))yield p.join(x,f);
 }
}

const seen=new Set(),rows=[],summary={partsRead:0,nativeReaderStopped:0,withoutScopedNativeSurface:0,
  displayReaderStopped:0,noUniqueSavedFace:0};
for(const source of sources)for(const file of walk(source)){
 const b=fs.readFileSync(file),h=crypto.createHash('sha256').update(b).digest('hex');
 if(seen.has(h))continue;
 seen.add(h);summary.partsRead++;
 let B,M;
 try{B=P.readBody(b);M=N.build(B.parsed);}catch{summary.nativeReaderStopped++;continue;}
 const F=M.faces.filter(f=>!f.loops.some(L=>L.coedges.length)&&
       (f.surface.type==='sphere'||f.surface.type==='torus'&&f.surface.R>f.surface.r));
 if(!F.length){summary.withoutScopedNativeSurface++;continue;}
 let disp;
 try{disp=D.parseSLDPRT(b,z.inflateRawSync,z.inflateSync).faces;}catch{summary.displayReaderStopped++;continue;}
 for(const f of F){
  const mirror=disp.filter(v=>v.surface?.faceId===f.displayId||M.faces.length===1&&disp.length===1);
  if(mirror.length!==1){summary.noUniqueSavedFace++;continue;}
  const S=f.surface,H=addresses(S,mirror[0]);
  const first={file:h,schema:B.parsed.header.schema,face:f.displayId,type:S.type,m:H.m,n:H.n};
  if(H.failure)rows.push({...first,...H});
  else rows.push({...first,matches:compare(S,H),distinct:H.distinct.length,raw:H.rows.length,
                   maxAngularDeviationRad:H.angularError});
 }
}
console.log(JSON.stringify({summary,faces:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.face-b.face)}));
