'use strict';
const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const [root,input,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const hash=b=>createHash('sha256').update(b).digest('hex'),L=Math.hypot,T=1e-9;
const sub=(a,b)=>a.map((x,j)=>x-b[j]),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const counts={},seen=new Set(),want=new Map(),out=[];
const inc=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const x of JSON.parse(fs.readFileSync(input,'utf8'))){
 if(!want.has(x[0]))want.set(x[0],[]);
 want.get(x[0]).push(x);
}
function cyl(part){
 if(part.error||topology(part).errors.length)return null;
 const g=build(part);
 return g.faces.filter(f=>f.surface?.type==='cylinder').map(f=>{
  const levels=[];
  let complete=true;
  for(const loop of f.loops)for(const k of loop.coedges){
   const edge=g.edges.get(k.edge);
   let curve=edge?.curve;
   while(curve?.type==='trimmed')curve=curve.basis;
   if(curve?.type==='circle'&&Math.abs(Math.abs(dot(curve.n,f.surface.a))-1)<=1e-12){
    levels.push(dot(curve.c,f.surface.a));
   }else if(curve?.type==='line'&&edge.v?.length===2&&edge.v.every(x=>g.vertices.get(x)?.p)){
    for(const v of edge.v)levels.push(dot(g.vertices.get(v).p,f.surface.a));
   }else complete=false;
  }
  const bounds=complete&&levels.length?[Math.min(...levels),Math.max(...levels)]:null;
  return [f.id,f.body,f.surface.p,f.surface.a,f.surface.r,bounds];
 });
}
for(const subdir of ['test files new','test files original','test files online']){
 const start=p.join(root,subdir);
 for(const rel of fs.readdirSync(start,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const f=fs.readFileSync(p.join(start,rel)),d=hash(f);
  if(!want.has(d)||seen.has(d))continue;seen.add(d);
  const all=streams(f),cache=new Map();
  for(const [_,i,c,name,at,pref,O,D,e,copy,key] of want.get(d)){
   const b=Buffer.from(all[name]),n=name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!cache.has(n)){
    const q=sections(all[n],0).out,states=[];
    for(const [j,b] of q.entries()){
     if(b.kind!=='partition')continue;
     const base={bytes:Buffer.from(b.body),parsed:xt.parse(b.body,true)};
     if(base.parsed.error)continue;
     function save(stage,s){
      const A=cyl(s);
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
   const matches=[],radii=new Set();
   for(const [mode,stage,C] of cache.get(n)){
    const select=C.filter(x=>Math.abs(Math.abs(dot(x[3],D))-1)<=1e-12&&L(...cross(sub(x[2],O),D))<=T);
    if(!select.length)continue;
    const same=select.filter(x=>{
     if(!x[5])return false;
     const [a,z]=e.map(y=>dot(x[3],y)).sort((u,v)=>u-v);
     return Math.abs(a-x[5][0])<=T&&Math.abs(z-x[5][1])<=T;
    });
    for(const x of select)radii.add(x[4]);
    matches.push([mode,stage,select.map(x=>[x[0],x[1],x[4]]),same.map(x=>x[0])]);
   }
   inc('inputs');inc('coaxial',!!matches.length);inc('oneDistinctRadius',radii.size===1);
   inc('finalCoaxial',matches.some(x=>x[0]==='final'));inc('anyExtentsExact',matches.some(x=>x[3].length));
   const fields=[];
   for(let q=at-112;q<Math.min(pref+260,b.length-8);q++){
    const v=b.readDoubleLE(q);
    if(Math.abs(v)<1e-6||Math.abs(v)>10)continue;
    for(const r of radii)if(Math.abs(r-v)<=T)fields.push([q-at,q-pref,r,v]);
   }
   out.push([d.slice(0,8),i,c,at,pref,copy,key,matches,[...radii],fields]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
