'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,checked]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(fs.readFileSync(checked));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const distance2=(v,w)=>Math.hypot(v[0]-w[0],v[1]-w[1]);

function predict(b){
 const seed=[0,8,16].map(k=>b.readDoubleLE(K.seed+k));
 const p=b.readDoubleLE(K.pitch[0]),theta=b.readDoubleLE(K.angle[0]),r=b.readDoubleLE(K.radius[0]);
 if(p!==K.pitch[1]||theta!==K.angle[1]||r!==K.radius[1])throw Error('wrong pattern scalars');
 const P=K.members.map(([g,j,o,i,k])=>{
  const x=b.readDoubleLE(o+5),y=b.readDoubleLE(o+13);
  if(b.readUInt32LE(o)!==j||b.readDoubleLE(o+21)!==0||b.readDoubleLE(o+29)!==1)
   throw Error('wrong counted pattern row');
  return {g,j,o,i,k,position:[seed[0]+x,seed[1]+y]};
 });
 return {P,seed,p,theta,r};
}

function attrs(parsed){
 const V=new Map(parsed.nodes.map(n=>[n.index,n])),atoms=new Map(),mod=new Map();
 for(const n of parsed.nodes){
  if(n.type!==81)continue;
  const key=V.get(V.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(j=>V.get(j)?.type===82?Array.from(V.get(j).values.values):[]);
  if(v.length===1)(key==='ATOM_ID_2001'?atoms:mod).set(n.values.owner,v[0]);
 }
 return {atoms,mod};
}

function check(P,before,after){
 const U=before.M,V=after.M;
 const earlier=U.faces.filter(f=>before.mod.get(f.body)===356);
 const oldAtom=new Set(earlier.map(f=>before.atoms.get(f.body)));
 if(oldAtom.size!==1||!oldAtom.has(113)||earlier.some(f=>f.surface.type==='cylinder'))
  throw Error('unexpected pre-pattern body');
 const faces=V.faces.filter(f=>after.mod.get(f.body)===371);
 const nextAtom=new Set(faces.map(f=>after.atoms.get(f.body)));
 if(nextAtom.size!==1||!nextAtom.has(114))throw Error('unexpected pattern body');
 const cyl=faces.filter(f=>f.surface.type==='cylinder'),r=P.r;
 const caps=faces.filter(f=>f.surface.type==='plane'&&Math.abs(Math.abs(f.surface.n[2])-1)<=A&&f.loops.length===164)
   .sort((x,y)=>x.surface.p[2]-y.surface.p[2]);
 if(cyl.length!==163||caps.length!==2||Math.abs(caps[1].surface.p[2]-P.seed[2])>T)
  throw Error('wrong pattern cylinders or caps');
 const oldCaps=earlier.filter(f=>f.surface.type==='plane'&&Math.abs(Math.abs(f.surface.n[2])-1)<=A&&f.loops.length===1);
 if(caps.some(c=>!oldCaps.some(f=>Math.abs(f.surface.p[2]-c.surface.p[2])<=T)))
  throw Error('cap level does not exist before the pattern');
 const circles=[];
 for(const f of caps){
  const Cr=new Map();
  for(const l of f.loops){
   if(l.coedges.length!==1)continue;
   const k=l.coedges[0].edge,e=V.edges.get(k);
   let q=e.curve;
   while(q?.type==='trimmed')q=q.basis;
   if(q?.type==='circle')Cr.set(k,q);
  }
  if(Cr.size!==163)throw Error('wrong number of cap circles');
  circles.push(Cr);
 }
 const candidates=(pos,rad)=>cyl.filter(f=>Math.abs(f.surface.r-rad)<=T&&
       Math.abs(Math.abs(f.surface.a[2])-1)<=A&&distance2(f.surface.p,pos)<=T);
 const hits=[],used=new Set();
 const controls={shiftedCentre:0,shiftedRadius:0,changedPitch:0,seedOnly:0};
 let maxCentre=0,maxRadius=0,maxCap=0;
 for(const q of P.P){
  const {position:pos,i,k}=q;
  const m=candidates(pos,r);
  if(m.length!==1||used.has(m[0].id))throw Error('missing unique patterned hole');
  const [f]=m;
  used.add(f.id);
  const allowed=new Set(f.loops.flatMap(l=>l.coedges.map(e=>e.edge)));
  const rim=circles.map((C,k)=>{
   const U=[...C].filter(([j,x])=>allowed.has(j)&&distance2(x.c,pos)<=T&&
         Math.abs(x.c[2]-caps[k].surface.p[2])<=T&&Math.abs(x.r-r)<=T&&Math.abs(Math.abs(x.n[2])-1)<=A);
   if(U.length!==1)throw Error('patterned hole lacks two cap circle witnesses');
   const [[id,x]]=U;
   maxCap=Math.max(maxCap,distance2(x.c,pos),Math.abs(x.c[2]-caps[k].surface.p[2]),Math.abs(x.r-r));
   return id;
  });
  maxCentre=Math.max(maxCentre,distance2(f.surface.p,pos));
  maxRadius=Math.max(maxRadius,Math.abs(f.surface.r-r));
  controls.shiftedCentre+=candidates([pos[0]+1e-6,pos[1]],r).length;
  controls.shiftedRadius+=candidates(pos,r+1e-6).length;
  const alt=P.p+1e-6;
  controls.changedPitch+=candidates([P.seed[0]+i*alt*Math.sin(P.theta),
                                    P.seed[1]+k*alt*Math.cos(P.theta)],r).length;
  controls.seedOnly+=Number(distance2(pos,P.seed)<=T);
  hits.push([q.g,q.j,f.id,rim]);
 }
 if(controls.shiftedCentre||controls.shiftedRadius||controls.changedPitch!==1||controls.seedOnly!==1)
  throw Error('pattern controls did not separate false inputs');
 return {earlierState:8262,earlierAtom:113,earlierModifier:356,earlierHoles:0,
         patternState:8595,patternAtom:114,patternModifier:371,cylinders:used.size,capCircleMatches:hits.length*2,
         maxCentreMetres:maxCentre,maxRadiusMetres:maxRadius,maxCapMetres:maxCap,controls,hits};
}

let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const data=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(data).digest('hex');
  if(found||h!==K.part)continue;
  found=true;
  const all=streams(data),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
  if(s.type!=='Config-N-ResolvedFeatures'||map.version!==19000)throw Error('wrong checked stream');
  const P=predict(Buffer.from(all[s.name]));
  const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(R.error)throw Error('bad partition framing');
  const H=new Map();
  for(const [i,u] of R.out.entries()){
   if(u.kind!=='partition')continue;
   const bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true),later=R.out[i+1];
   if(parsed.error)throw Error('native parse');
   if(later?.kind!=='deltas')continue;
   const e=delta(Buffer.from(later.body),{bytes,parsed},XT,(q,live)=>{
    if(q.id!==8262&&q.id!==8595)return;
    const state={...parsed,nodes:[...live.values()]};
    if(topology(state).errors.length||H.has(q.id))throw Error('unexpected native history state');
    H.set(q.id,{M:build(state),...attrs(state)});
   });
   if(e.error||Object.keys(e.mismatch??{}).length)throw Error('incomplete native history');
  }
  if(H.size!==2)throw Error('both checked native states are needed');
  console.log(JSON.stringify(check(P,H.get(8262),H.get(8595))));
 }
}
if(!found)throw Error('missing checked fixture');
