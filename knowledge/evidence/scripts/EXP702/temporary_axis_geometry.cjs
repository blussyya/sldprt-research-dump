'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,input,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex'),L=Math.hypot,T=1e-9;
const sub=(a,b)=>a.map((x,j)=>x-b[j]),dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
const add=(a,b,k=1)=>a.map((x,j)=>x+k*b[j]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const C={},seen=new Set(),want=new Map(),out=[];
const inc=(k,n=1)=>{C[k]=(C[k]??0)+n;};
for(const x of JSON.parse(fs.readFileSync(input,'utf8')).rows){
 inc('allIndependentlyLocatedReceivers');
 if(x[13].length!==1)continue;
 if(!want.has(x[0]))want.set(x[0],[]);
 want.get(x[0]).push(x);
}
function native(part){
 if(part.error||topology(part).errors.length)return null;
 const g=build(part);
 return g.faces.flatMap(f=>{
  const s=f.surface;
  if(s?.type==='cylinder'||s?.type==='cone'){
   if(!s.p||!s.a)return [];
   return [[f.id,f.body,s.type,s.p,s.a,s.r]];
  }
  return [];
 });
}
for(const subdir of ['test files new','test files original','test files online']){
 const start=p.join(root,subdir);
 for(const rel of fs.readdirSync(start,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const f=fs.readFileSync(p.join(start,rel)),d=hash(f);
  if(!want.has(d)||seen.has(d))continue;seen.add(d);
  const all=streams(f),cache=new Map();
  for(const [_,i,c,name,at,sketch,last,kind,ptr,refEnd,h,indices,points,[placement],names] of want.get(d)){
   const n=name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!cache.has(n)){
    const states=[],q=all[n]?sections(all[n],0).out:[];
    for(const [j,b] of q.entries()){
     if(b.kind!=='partition')continue;
     const base={bytes:Buffer.from(b.body),parsed:xt.parse(b.body,true)};
     if(base.parsed.error)continue;
     function save(stage,s){
      const A=native(s);
      if(A)states.push([stage===null?'final':stage.header[4]?'fork':'history',stage?.id??null,A]);
     }
     save(null,base.parsed);
     if(q[j+1]?.kind==='deltas'){
      const R=delta(Buffer.from(q[j+1].body),base,xt,(stage,live)=>save(stage,{...base.parsed,nodes:[...live.values()]}));
      if(R.error||Object.keys(R.mismatch??{}).length)throw Error('unverified native delta');
     }
    }
    cache.set(n,states);
   }
   const [p0,O,N,R]=placement, directions=[0,1].map(k=>R.filter((_,i)=>i%3===k));
   const project=x=>directions.map(u=>dot(sub(x,O),u));
   const G=points.map(([x,y])=>add(add(O,directions[0],x),directions[1],y));
   const matches=[],shadow=[],control=[];
   for(const [mode,stage,S] of cache.get(n)){
    function cmp(F){
     const [id,body,ty,origin,dir,radius]=F;
     const orth=L(...cross(dir,N))<=1e-12;
     const direct=G.every(point=>L(...cross(sub(point,origin),dir))<=T);
     const xy=project(origin), v=project(add(origin,dir)), D=sub(v,xy), l=L(...D);
     const projected=points.every(x=>l<1e-12?L(...sub(x,xy))<=T:
       Math.abs((x[0]-xy[0])*D[1]-(x[1]-xy[1])*D[0])/l<=T);
     const shifted=directions.some(u=>Math.abs(dot(u,dir))<.999&&G.every(P=>L(...cross(sub(add(P,u,1e-6),origin),dir))<=T));
     const axisFirst=dir.find(v=>Math.abs(v)>1e-10);
     const canonical=(axisFirst<0?dir.map(x=>-x):dir).map(x=>Math.round(x*1e11)/1e11+0);
     return [direct,projected,shifted,[id,body,ty,radius,orth,canonical]];
    }
    const D=[],P=[],H=[];
    for(const q of S){
     const [exact,proj,shift,short]=cmp(q);
     if(exact)D.push(short);
     if(proj)P.push(short);
     if(shift)H.push(short);
    }
    if(D.length)matches.push([mode,stage,D]);
    if(P.length)shadow.push([mode,stage,P]);
    if(H.length)control.push([mode,stage,H]);
   }
   inc('receiversWithPose');
   inc('nativeHistoryAvailable',cache.get(n).length>0);
   inc('directAxisMatch',!!matches.length);
   const axes=new Set(matches.flatMap(m=>m[2].map(n=>n[5].join(','))));
   inc('uniqueAxisDirection',axes.size===1);
   inc('distinctCrossingDirections',axes.size>1);
   inc('oneNativeFaceNumber',new Set(matches.flatMap(m=>m[2].map(n=>n[0]))).size===1);
   inc('axisNormalToPlane',axes.size===1&&matches.every(m=>m[2].every(n=>n[4])));
   inc('finalAxisMatch',matches.some(m=>m[0]==='final'));
   inc('earlierAxisOnly',!!matches.length&&!matches.some(m=>m[0]==='final'));
   inc('onlyProjected',!matches.length&&!!shadow.length);
   inc('shiftedNoncollinear',!!control.length);
   inc('singleRadiusAcrossFullMatches',new Set(matches.flatMap(x=>x[2].map(y=>y[3]))).size===1);
   out.push([d.slice(0,8),i,c,at,sketch,kind,ptr,refEnd,h,p0,matches,shadow,control]);
  }
 }
}
console.log(JSON.stringify({counts:C,rows:out.sort()},null,2));
