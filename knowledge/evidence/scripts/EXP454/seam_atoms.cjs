'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const src=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native'));
const R=require(path.join(src,'brep/procedural')),S=require(path.join(src,'brep/split'));
const G=require(path.join(src,'geom/eval'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const TAU=2*Math.PI,mod=(x,a)=>x-Math.floor(x/a)*a;
const angularBar=1e-9,linearBar=1e-9;
const norm=x=>Math.hypot(...x);
const sub=(x,y)=>x.map((a,k)=>a-y[k]);
const dis=(a,b)=>norm(sub(a,b));
const matches=(a,b)=>a.type===b.type&&a.type==='circle'&&Math.abs(a.r-b.r)<=linearBar&&dis(a.c,b.c)<=linearBar&&Math.min(dis(a.n,b.n),dis(a.n,b.n.map(x=>-x)))<=angularBar;
function graph(m){
 const em=new Map(m.faces.map(f=>[f.id,f]));
 return m.bodies.flatMap(b=>b.regions.filter(r=>r.type==='solid').map(r=>r.shells.map(s=>{
  const u=new Map();
  for(const [ids,rev] of [[s.faces,false],[s.reversed,true]])for(const id of ids){
   const f=em.get(id);
   for(const l of f.loops)for(const c of l.coedges){
    if(!u.has(c.edge))u.set(c.edge,[]);
    u.get(c.edge).push({f:c.edge,sense:c.sense!==rev,face:f.source??f.id});
   }
  }
  const singles=[...u].filter(([,uses])=>uses.length===1).map(([id,[k]])=>({...k,e:m.edges.get(id)}));
  const groups=[];
  for(const item of singles.filter(x=>x.e.source==='seam'&&x.e.curve.type==='circle')){
   const found=groups.find(g=>g[0].face===item.face&&matches(g[0].e.curve,item.e.curve));
   if(found)found.push(item);
   else groups.push([item]);
  }
  const stats=groups.map(group=>{
   const basis=group[0].e.curve;
   const Y=G.cross(basis.n,basis.x);
   function angle(e,t){
    const xyz=sub(G.curvePoint(e.curve,t),basis.c);
    return mod(Math.atan2(G.dot(xyz,Y),G.dot(xyz,basis.x)),TAU);
   }
   const intervals=[];
   for(const {e,sense} of group){
    const span=(e.t1-e.t0)*Math.sign(G.dot(basis.n,e.curve.n));
    const begin=span>0?angle(e,e.t0):angle(e,e.t1);
    const end=begin+Math.abs(span),d=(sense?1:-1)*Math.sign(span);
    if(end>TAU)intervals.push([begin,TAU,d],[0,end-TAU,d]);
    else intervals.push([begin,end,d]);
   }
   const candidates=[0,TAU,...intervals.flatMap(([a,b])=>[a,b])].sort((a,b)=>a-b);
   const cuts=[];
   for(const t of candidates)if(!cuts.length||t-cuts.at(-1)>angularBar)cuts.push(t);
   let singlyCovered=0,balanced=0,overTwo=0,netArc=0;
   for(let i=1;i<cuts.length;i++){
    const a=cuts[i-1],z=cuts[i],m=(a+z)/2;
    const selected=intervals.filter(([p,q])=>p<m&&m<q);
    const k=selected.length,d=selected.reduce((s,r)=>s+r[2],0);
    if(d)netArc+=z-a;
    if(k===1)singlyCovered+=z-a;
    if(k>2)overTwo+=z-a;
    if(k&&d===0)balanced+=z-a;
   }
   return {face:group[0].face,halfArcs:group.filter(({e})=>Math.abs(Math.abs(e.t1-e.t0)-Math.PI)<=angularBar).length,
           edgeCount:group.length,singlyCovered,balanced,overTwo,netArc};
  });
  return {faces:s.faces.length+s.reversed.length,edges:u.size,single:singles.length,notTwo:[...u.values()].filter(a=>a.length!==2).length,
          seamSingles:stats.reduce((s,r)=>s+r.edgeCount,0),groups:stats};
 })));
}
for(const file of process.argv.slice(3)){
 const raw=fs.readFileSync(file),part=path.basename(file).slice(0,-7),all=P.streams(raw,codec);
 const keep=Object.fromEntries(Object.entries(all).filter(([k])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
 const p=P.extractPrimary(raw,keep,codec);
 const chosen=part==='114652'?p.candidates.find(k=>/Config-3-Partition$/i.test(k)):p.name;
 const model=N.build(P.assemble(keep,chosen,codec,{}).parsed);
 const result={part,sha:crypto.createHash('sha256').update(raw).digest('hex'),native:graph(model)};
 try{result.split=graph(S.split(R.resolve(model,{})));}catch(e){result.error=String(e.message);}
 console.log(JSON.stringify(result));
}
