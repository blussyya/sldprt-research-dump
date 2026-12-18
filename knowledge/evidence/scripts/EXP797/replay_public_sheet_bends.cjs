'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps]=process.argv.slice(2).map(k=>p.resolve(k));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const target=new Map(['16cf9b74','49282cec','4e624b14','584c64c0','f6e650c0'].map(d=>[d,[16000,.0007366]]));
const seen=new Set();
function measure(X,r){
 const N=new Map(X.map(x=>[x.index,x]));
 const atoms=new Map(),mods=new Map();
 for(const n of X){
  if(n.type!==81)continue;
  const D=N.get(n.values.definition);
  const key=N.get(D?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const fields=n.values.fields.flatMap(i=>{
   const q=N.get(i);
   return q?.type===82?Array.from(q.values.values):[];
  });
  if(fields.length!==1)continue;
  (key==='ATOM_ID_2001'?atoms:mods).set(n.values.owner,fields[0]);
 }
 const groups=new Map(),values=new Map(),hits=[],surface=[];
 for(const v of X){
  if(v.type!==14)continue;
  const S=N.get(v.values.surface);
  if(S?.type!==51)continue;
  const owner=N.get(v.values.shell)?.values?.body??N.get(v.values.front_shell)?.values?.body;
  if(!Number.isFinite(S.values.radius))throw Error('non-finite native radius');
  if(!owner)continue;
  const a=atoms.get(owner),mod=mods.get(owner), bank=values.get(a)??new Set(); bank.add(S.values.radius);values.set(a,bank);
  const key=JSON.stringify([owner,S.values.pvec,S.values.axis]);
  const verts=[],circles=[];
  const dot3=(a,b)=>a.reduce((x,y,i)=>x+y*b[i],0);
  const diff=(a,b)=>a.map((x,i)=>x-b[i]);
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const directed=(edge,c)=>{
   const e=N.get(edge.values.fin),n=N.get(e.values.other);
   if(e.values.sense!=='+'||n.values.sense!=='-')throw Error('unexpected circle edge direction');
   const point=k=>N.get(N.get(k.values.vertex)?.values?.point)?.values?.pvec;
   const {centre,normal,x_axis,sense}=c.values;
   const Y=cross(normal,x_axis);
   const theta=P=>{const Q=diff(P,centre);return Math.atan2(dot3(Q,Y),dot3(Q,x_axis));};
   if(!point(n)||!point(e))return null;
   const start=theta(point(n)),stop=theta(point(e));
   const angle=(sense==='+'?stop-start:start-stop);
   return (angle+2*Math.PI)%(2*Math.PI);
  };
  for(let l=v.values.loop;l;l=N.get(l).values.next){
   const start=N.get(l).values.fin;let i=start,t=0;
   do{
    const f=N.get(i),n=N.get(f.values.vertex),Q=N.get(n?.values?.point)?.values?.pvec;
    if(Q)verts.push(Q);
    const e=N.get(f.values.edge),c=N.get(e?.values?.curve??f.values.curve);
    if(c?.type===133){
     const B=N.get(c.values.basis_curve);
     if(B?.type===31)circles.push([e.index,c.index,B.index,c.values.parm_1,c.values.parm_2,B.values.radius]);
    }else if(c?.type===31)circles.push([e.index,c.index,c.index,null,directed(e,c),c.values.radius]);
    i=f.values.forward;
    if(++t>10000)throw Error('invalid native synthetic loop');
   }while(i!==start);
  }
  const X=S.values.x_axis,A=S.values.axis,P=S.values.pvec;
  const Y=[A[1]*X[2]-A[2]*X[1],A[2]*X[0]-A[0]*X[2],A[0]*X[1]-A[1]*X[0]];
  const dot=(x,y)=>x.reduce((s,t,i)=>s+t*y[i],0);
  const angles=verts.map(V=>V.map((x,i)=>x-P[i])).map(w=>(Math.atan2(dot(w,Y),dot(w,X))+2*Math.PI)%(2*Math.PI)).sort((a,b)=>a-b);
  let width=angles.length?2*Math.PI-Math.max(angles[0]+2*Math.PI-angles.at(-1),...angles.slice(1).map((z,i)=>z-angles[i])):null;
  surface.push([a,mod,v.index,S.values.radius,width,verts.length,circles,JSON.parse(key)]);
  if(!groups.has(key))groups.set(key,new Set());
  groups.get(key).add(S.values.radius);
  if(Math.abs(S.values.radius-r)<=1e-9)hits.push([a,mod,v.index,S.values.radius]);
 }
 return {axisGroups:[...groups].map(([spec,R])=>[JSON.parse(spec),[...R].sort((x,y)=>x-y)]),surface,hits,radii:[...values].map(([id,V])=>[id,[...V].sort((a,b)=>a-b)]),pairs:[...groups.values()].filter(w=>w.size>=2).map(w=>[...w].sort((a,b)=>a-b))};
}
for(const folder of ['original','new','online']){
 const dir=p.join(root,'test files '+folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,f)),hash=createHash('sha256').update(bytes).digest('hex'),d=hash.slice(0,8);
  if(seen.has(d)||!target.has(d))continue;
  seen.add(d);
  const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
  const all=P.streams(bytes),run=[];
  for(const s of M.streams.filter(q=>q.type==='Config-N-ResolvedFeatures')){
   if(!Buffer.from(all[s.name]??[]).includes(Buffer.from('moTemplateSheetMetal_c')))continue;
   const key=s.name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!(key in all)||M.version!==target.get(d)[0])throw Error('sheet template configuration mismatch');
   const framed=P.sections(Buffer.from(all[key]),0);
   if(framed.error)throw Error('sheet template partition framing');
   const ar=framed.out;
   for(let i=0;i<ar.length;i++){
    if(ar[i].kind!=='partition')continue;
    const raw=Buffer.from(ar[i].body),x=xt.parse(raw,true),next=ar[i+1];
    if(x.error)throw Error('sheet template native partition parse');
    const radius=target.get(d)[1];
    run.push([s.id,i,'final',measure(x.nodes,radius)]);
    if(next?.kind==='deltas'){
     const q=delta(Buffer.from(next.body),{bytes:raw,parsed:x},xt,(stage,live)=>{
      run.push([s.id,i,stage.id,measure([...live.values()],radius)]);
     });
     if(q.error||Object.keys(q.mismatch??{}).length)throw Error('sheet template native history replay');
    }
   }
  }
  console.log(JSON.stringify([d,target.get(d)[0],run]));
 }
}

if(seen.size!==target.size)throw Error('missing a sheet template fixture');
