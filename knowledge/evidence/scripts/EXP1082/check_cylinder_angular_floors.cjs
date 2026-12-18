'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [reader,reports,...roots]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(reader,'src/parasolid/partition')),{build}=require(p.join(reader,'src/brep/native')),
 G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const Q=new Map(),stats={},rows=[];
const bump=(k,n=1)=>stats[k]=(stats[k]??0)+n;
const read=n=>JSON.parse(n.endsWith('.xz')?execFileSync('xz',['-dc',n],{maxBuffer:32*1024*1024}):fs.readFileSync(n));
for(const n of fs.readdirSync(reports).sort().filter(n=>/\.json(?:\.xz)?$/.test(n))){
 for(const q of read(p.join(reports,n)).rows){
  if(!q.checks.every(r=>r?.same))continue;
  const [a,b]=q.checks;
  if(a.n!==b.n){bump('differentGridAtEnds');continue;}
  if(a.n<3){bump('degenerateGrid');continue;}
  if(a.n<=24)bump('atOrBelow24');
  if(!Q.has(q.file))Q.set(q.file,new Map());
  Q.get(q.file).set(q.face,[q,a.n]);
 }
}
 function box(M,body){
  const faces=M.faces.filter(f=>f.body===body),ids=[...new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(q=>q.edge))))],
   supports=[...new Set(faces.map(f=>f.surface.type))].sort(),curves=new Set(),E=[];
  let bounded=faces.every(f=>['plane','cone','cylinder'].includes(f.surface.type)&&f.loops.length);
  for(const id of ids){
   const edge=M.edges.get(id),basis=edge.curve.type==='trimmed'?edge.curve.basis:edge.curve;
   curves.add(basis.type);
   for(const i of edge.v??[]){const v=M.vertices.get(i);if(v)E.push(v.p);}
   if(basis.type==='line'&&(edge.v?.length??0)>=2)continue;
   if(basis.type!=='circle'&&basis.type!=='ellipse'){bounded=false;continue;}
   let path;
   try{path=edgePath(edge,M.vertices);}catch{bounded=false;continue;}
   const {c,t0,t1}=path,[a,b]=[t0,t1].sort((x,y)=>x-y);
   if(!Number.isFinite(a+b)||b-a>4*Math.PI){bounded=false;continue;}
   const v=c.type==='circle'?[c.r,c.r]:[c.r1??c.a,c.r2??c.b],Y=G.cross(c.n,c.x);
   E.push(G.curvePoint(c,a),G.curvePoint(c,b));
   for(let j=0;j<3;j++){
    const t=Math.atan2(Y[j]*v[1],c.x[j]*v[0]);
    for(let k=Math.ceil((a-t)/Math.PI);k<=Math.floor((b-t)/Math.PI);k++)E.push(G.curvePoint(c,t+k*Math.PI));
   }
  }
  if(!E.length)return {supports,curves:[...curves].sort(),bounded:false,diagonal:null};
  const dims=[0,1,2].map(k=>Math.max(...E.map(p=>p[k]))-Math.min(...E.map(p=>p[k])));
  return {supports,curves:[...curves].sort(),bounded:bounded&&dims.every(Number.isFinite),diagonal:Math.hypot(...dims)};
 }

function safeInterval(r,n){
 return [r*(1-Math.cos(Math.PI/n)),r*(1-Math.cos(Math.PI/(n-1)))];
}
function fit(D,fac,N){
 const match=[];
 for(let q=1;q<=105;q++){
  const d=fac*D/(6+1.6*q);
  if(N.every(e=>e.interval[0]<=d&&d<e.interval[1]))match.push(q);
 }
 return match;
}
for(const root of roots){
 for(const fn of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(fn)||fn.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,fn)),h=createHash('sha256').update(bytes).digest('hex'),target=Q.get(h);
  if(!target)continue;
  Q.delete(h);bump('files');
  const all=P.streams(bytes,codec),native=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const primary=P.extractPrimary(bytes,native,codec),model=P.assemble(native,primary.name,codec,{}).parsed;
  if(model.error){bump('partitionError');continue;}
  const M=build(model),by=new Map();
  for(const f of M.faces){
   if(!target.has(f.id))continue;
   const [q,n]=target.get(f.id);
   if(f.surface.type!=='cylinder'||f.surface.r!==q.r)throw Error('native cylinder witness');
   if(!by.has(f.body))by.set(f.body,[]);
   by.get(f.body).push({face:f.id,r:q.r,n,interval:safeInterval(q.r,n)});
  }
  const B=[];
  for(const [body,arr]of by){
   const bounds=box(M,body);
   if(!bounds.bounded){bump('missingAnalyticBox');continue;}
   bump('analyticBoxes');
   bump('measuredFaces',arr.length);
   const lo=Math.max(...arr.map(q=>q.interval[0])),hi=Math.min(...arr.map(q=>q.interval[1]));
   const radii=new Set(arr.map(q=>Math.round(q.r*1e9)));
   const fits=Object.fromEntries([.025,.05].map(k=>[k,fit(bounds.diagonal,k,arr)]));
   const floor=Math.min(...arr.map(q=>q.n));
   function withFloor(n){
    const upper=Math.min(...arr.filter(q=>q.n!==n).map(q=>q.interval[1]));
    return Number.isFinite(upper)?upper:null;
   }
   const floorHi=withFloor(floor);
   function mode(factor,n){
    const hi=withFloor(n);
    if(arr.some(q=>q.n<n))return [];
    return Array.from({length:105},(_,i)=>i+1).filter(q=>{
     const d=factor*bounds.diagonal/(6+1.6*q);
     return lo<=d&&(hi===null||d<hi);
    });
   }
   const floorFit=Object.fromEntries([.025,.05].map(k=>[k,mode(k,floor)]));
   const fixed24Fit=Object.fromEntries([.025,.05].map(k=>[k,mode(k,24)]));
   B.push({body,box:bounds,faces:arr,radii:radii.size,lo,hi,fits,floor,floorHi,floorFit,fixed24Fit});
  }
  if(!B.length)continue;
  rows.push({file:h,code:[...target.values()][0][0].code,bodies:B});
 }
}
if(Q.size)throw Error('missing source files');
console.log(JSON.stringify({stats,rows:rows.sort((a,b)=>a.file.localeCompare(b.file))},null,2));
