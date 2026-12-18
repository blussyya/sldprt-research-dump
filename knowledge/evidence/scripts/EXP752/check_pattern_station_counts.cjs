'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(d=>p.resolve(d));
const P=require(p.join(reader,'src/parasolid/partition.js')),xt=require(p.join(reader,'src/parasolid/xt.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const T=1e-9, dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0), mul=(a,s)=>a.map(x=>x*s),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const mag=a=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>mul(a,1/mag(a));
function stations(points,axis){
 const sorted=points.map(q=>dot(q,axis)).sort((a,b)=>a-b), groups=[];
 for(const x of sorted){
  if(groups.length&&x-groups.at(-1)[0]<=T)groups.at(-1)[1]++;
  else groups.push([x,1]);
 }
 return groups.map(g=>g[1]);
}
const out=[];
for(const group of ['test files original','test files new','test files online']){
 const folder=p.join(root,group);
 for(const name of fs.readdirSync(folder,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(name)||name.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(folder,name)),sig=createHash('sha256').update(raw).digest('hex'),d=sig.slice(0,8);
  if(d!=='c613782b')continue;
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sig+'.json.gz'))));
  if(map.sha!==sig)throw Error('unexpected fixture');
  const all=P.streams(raw);
  for(const s of map.streams){
   const m=s.name.match(/(?:Contents\/)?Config-(\d+)-Partition$/);
   if(!m)continue;
   const cfg=Number(m[1]);
   const sections=P.sections(all[s.name],0).out.slice(0,1);
   for(const section of sections){
    const X=xt.parse(section.body,true);
    if(X.error)throw Error('native partition read');
    const TGraph=topology(X);
    const G=build(X), cylinders=[];
    for(const f of G.faces){
     const g=f.surface;
     if(g.type!=='cylinder')continue;
     if(!Number.isFinite(g.r)||g.r<=0||!g.p.every(Number.isFinite)||Math.abs(mag(g.a)-1)>1e-10)
      throw Error('invalid native cylinder');
     const axis=g.a.find(t=>Math.abs(t)>1e-12)<0?mul(g.a,-1):g.a;
     const point=sub(g.p,mul(axis,dot(g.p,axis)));
     let found=cylinders.find(v=>Math.abs(v.r-g.r)<=T&&mag(cross(v.axis,axis))<=1e-10);
     if(!found){found={axis,r:g.r,points:[]};cylinders.push(found);}
     if(!found.points.some(v=>mag(sub(point,v))<=T))found.points.push(point);
    }
    const ranked=cylinders.sort((a,b)=>b.points.length-a.points.length);
    const biggest=ranked[0];
    if(!biggest)continue;
    const candidates=[];
    for(const c of ranked){
     if(c.points.length<3||mag(cross(c.axis,biggest.axis))>1e-10)continue;
     const d=unit(sub(c.points[0],c.points[1]));
     if(!c.points.every(q=>mag(cross(sub(q,c.points[0]),d))<=T))continue;
     const along=c.points.map(q=>dot(q,d)).sort((x,y)=>x-y),gap=along[1]-along[0];
     if(along.slice(1).every((q,i)=>Math.abs((q-along[i])-gap)<=T))candidates.push([c.points.length,d]);
    }
    candidates.sort((a,b)=>b[0]-a[0]);
    if(!candidates.length||candidates[1]?.[0]===candidates[0][0])continue;
    const [hint,v]=candidates[0], observed=stations(biggest.points,v);
    const turned=stations(biggest.points,cross(biggest.axis,v));
    out.push([cfg,s.id,biggest.points.length,hint,observed,turned,TGraph.errors.length]);
   }
  }
 }
}
console.log(JSON.stringify({rows:out.sort((a,b)=>a[0]-b[0])},null,2));
