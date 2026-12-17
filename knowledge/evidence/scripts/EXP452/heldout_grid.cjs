'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const r=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(r,'parasolid/partition')),N=require(path.join(r,'brep/native')),D=require(path.join(r,'display'));
const J=require(path.join(r,'brep/display-join'));
const I=2*Math.PI,wrap=(a,min=0)=>a-Math.floor((a-min)/I)*I;
const diff=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const xF=p=>{ const t=Buffer.alloc(12);p.forEach((x,i)=>t.writeFloatLE(x===0?0:x,4*i));return t.toString('hex'); };
function countGrid(s,F){
 const Y=cross(s.a,s.x),V=Array.from({length:F.vertexCount},(_,i)=>Array.from(F.vertices.slice(i*3,i*3+3)));
 const uv=V.map(p=>{
  const x=diff(p,s.c),a=dot(x,s.a),i=dot(x,s.x),j=dot(x,Y),r=Math.hypot(i,j),t=wrap(Math.atan2(j,i),-1e-5),w=Math.atan2(a,s.type==='torus'?r-s.R:r);
  return [t,s.type==='sphere'?w:wrap(w,-1e-5),r];
 });
 const pTol=1e-7+4*Math.max(...s.c.map(Math.abs))*2**-23; // metres; classify the sphere poles
 const uvTol=1e-5; // radians; separate distinct grid directions
 function groups(a){
  const out=[];
  for(const v of a.sort((a,b)=>a-b))if(!out.length||v-out.at(-1)>uvTol)out.push(v);
  return out;
 }
 const tr=s.type==='torus',u=groups(uv.filter(r=>r[2]>pTol).map(r=>r[0])),v=groups(uv.map(r=>r[1]));
 const M=u.length,K=v.length;
 if(M<3||K<3)return {M,K,miss:'non-grid'};
 const near=(x,g)=>g.reduce((i,v,j)=>Math.abs(x-v)<Math.abs(x-g[i])?j:i,0);
 const uvIdx=uv.map(([a,b,r])=>[r>pTol?near(a,u):-1,near(b,v)]);
 const cells=Boolean(tr)?M*K:M*(K-2)+2;
 const ids=new Set(uvIdx.map(x=>x.join(':')));
 if(ids.size!==cells)return {M,K,distinct:ids.size,cells,miss:'not-full-grid'};
 const du=I/M,dv=tr?I/K:Math.PI/(K-1);
 const sU=0,sV=tr?0:-Math.PI/2;
 const uE=Math.max(...u.map((x,i)=>Math.abs(x-sU-i*du))),vE=Math.max(...v.map((x,i)=>Math.abs(x-sV-i*dv)));
 const rising=(i,j,n,p)=>i===j?0:p&&(i-j===n-1)?-1:p&&(j-i===n-1)?1:Math.abs(i-j)===1?Math.sign(i-j):0;
 let invalid=0;const diags=new Map();
 const sortedTrip=t=>t.map(p=>p.join(':')).sort().join('|');
 const ordered=t=>t.map((a,i)=>[a,t[(i+1)%3],t[(i+2)%3]].map(p=>p.join(':')).join('|')).sort()[0];
 const observed=new Set(),winding=new Set();
 for(let i=0;i<F.triangleIndices.length;i+=3){
  const t=Array.from(F.triangleIndices.slice(i,i+3),k=>uvIdx[k]);
  observed.add(sortedTrip(t));
  winding.add(ordered(t));
  for(let k=0;k<3;k++){
   const [a,b]=[t[k],t[(k+1)%3]];
   if(Math.min(a[0],b[0])<0||a[0]===b[0]||a[1]===b[1])continue;
   const e=[a,b].sort().join('/'),q=rising(a[0],b[0],M,true)*rising(a[1],b[1],K,tr);
   if(q===0)invalid++;
   diags.set(e,q);
  }
 }
 const signs=[...diags.values()];
 const expected=tr?M*K:M*(K-3);
 const points=new Map();for(let i=0;i<uvIdx.length;i++)points.set(uvIdx[i].join(':'),V[i]);
 const xyz=(t,w)=>{
  const cv=Math.cos(w),z=Math.sin(w),st=Math.sin(t),ct=Math.cos(t);
  const rho=(tr?s.R:0)+s.r*cv;
  return s.c.map((x,k)=>x+(s.x[k]*ct+Y[k]*st)*rho+s.a[k]*(s.r*z));
 };
 let exact=0,error=0;
 for(const [p,a] of points){
  const [i,j]=p.split(':').map(Number);
  const b=xyz(sU+(i<0?0:i)*du,sV+j*dv);
  exact+=xF(a)===xF(b);
  error=Math.max(error,Math.hypot(...a.map((x,k)=>x-Math.fround(b[k]))));
 }
 const connectivity=[];
 for(const sign of [1,-1]){
  const tris=new Set(),outward=new Set();
  function add(...t){
   const p=t.map(([i,j])=>xyz(sU+Math.max(0,i)*du,sV+j*dv));
   const n=cross(diff(p[1],p[0]),diff(p[2],p[0]));
   const mid=s.c.map((x,k)=>(p[0][k]+p[1][k]+p[2][k])/3-x);
   const ax=dot(mid,s.a),radial=mid.map((x,k)=>x-ax*s.a[k]);
   const len=Math.hypot(...radial);
   const target=tr?mid.map((x,k)=>x-s.R*radial[k]/len):mid;
   const check=dot(n,target);
   if(check===0)throw Error('triangle has no outward side');
   if(check<0)[t[1],t[2]]=[t[2],t[1]];
   tris.add(sortedTrip(t));
   outward.add(ordered(t));
  }
  function corner(i,j){return !tr&&(j===0||j===K-1)?[-1,j]:[i%M,j%K];}
  for(let i=0;i<M;i++)for(let j=0;j<(tr?K:K-1);j++){
   const a=corner(i,j),b=corner(i+1,j),c=corner(i+1,j+1),d=corner(i,j+1);
   if(!tr&&j===0)add(a,c,d);
   else if(!tr&&j===K-2)add(a,b,c);
   else if(sign===1){add(a,b,c);add(a,c,d);}
   else{add(a,b,d);add(b,c,d);}
  }
  connectivity.push([sign,tris.size,[...tris].filter(t=>observed.has(t)).length,[...outward].filter(t=>winding.has(t)).length]);
 }
 return {M,K,uE,vE,sU,sV,distinct:ids.size,diags:signs.length,expected,positive:signs.filter(x=>x===1).length,negative:signs.filter(x=>x===-1).length,invalid,observed:observed.size,connectivity,exact,error};
}
const seen=new Set();
for(const source of process.argv.slice(3))for(const rel of fs.statSync(source).isDirectory()?fs.readdirSync(source,{recursive:true}).sort():['.']){
 const f=path.join(source,rel);
 if(!/\.sldprt$/i.test(f))continue;
 const b=fs.readFileSync(f),h=crypto.createHash('sha256').update(b).digest('hex');
 if(seen.has(h))continue;seen.add(h);
 let p,m,d;
 try{
  p=P.readBody(b);m=N.build(p.parsed);
  if(!m.faces.some(f=>['sphere','torus'].includes(f.surface.type)&&f.loops.every(l=>l.coedges.length===0)))continue;
  d=D.parseSLDPRT(b,zlib.inflateRawSync,zlib.inflateSync).faces;
 }catch{continue;}
 const joined=J.join(d,m);
 for(const n of m.faces){
  const s=n.surface;
  if(!['sphere','torus'].includes(s.type)||n.loops.some(l=>l.coedges.length))continue;
  const Df=d.filter((x,i)=>x.edgeAnnotations.every(e=>!e.id)&&(joined[i].face===n||m.faces.length===1&&d.length===1));
  if(Df.length!==1)continue;
  console.log(JSON.stringify([h,p.parsed.header.schema,n.displayId,s.type,countGrid(s,Df[0])]));
 }
}
