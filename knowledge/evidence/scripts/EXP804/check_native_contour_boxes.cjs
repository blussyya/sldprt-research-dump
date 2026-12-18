'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,maps,evidence]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,N=1e-11,L=Math.hypot,tau=2*Math.PI;
const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const near=(a,b)=>L(...sub(a,b))<=T;
const mod=x=>((x%tau)+tau)%tau;
const ext=(o,v)=>{for(let i=0;i<3;i++){const j=v[i];if(j<o.min[i])o.min[i]=j;if(j>o.max[i])o.max[i]=j;}};
const fresh=()=>({min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity]});

function extendEdge(box,M,e){
 if(!e||!e.curve)return false;
 let c=e.curve;while(c.type==='trimmed')c=c.basis;
 const points=e.v?e.v.map(x=>M.vertices.get(x)?.p):[];
 if(points.some(x=>!x))return false;
 if(c.type==='line'){
  if(points.length!==2)return false;
  for(const q of points)ext(box,q);
  return true;
 }
 if(c.type!=='circle'||c.r<=T)return false;
 let raw;
 if(!points.length||points.length===2&&near(points[0],points[1])){
  return c.n.every((x,j)=>{
   const d=c.r*Math.sqrt(Math.max(0,1-x*x));
   box.min[j]=Math.min(box.min[j],c.c[j]-d);
   box.max[j]=Math.max(box.max[j],c.c[j]+d);return true;
  });
 }
 if(points.length!==2)return false;
 const r=points.map(q=>sub(q,c.c));
 if(r.some(x=>Math.abs(L(...x)-c.r)>T||Math.abs(dot(x,c.n))>T))return false;
 for(const q of points)ext(box,q);
 const from=r[0].map(x=>x/c.r), up=cross(c.n,from);
 let sweep=Math.atan2(dot(up,r[1]),dot(from,r[1]));
 if(e.sameSense&&sweep<=0)sweep+=tau;
 if(!e.sameSense&&sweep>=0)sweep-=tau;
 for(let j=0;j<3;j++){
  const a=Math.atan2(up[j],from[j]);
  for(const th of [a,a+Math.PI]){
   const gap=e.sameSense?mod(th):mod(-th);
   if(gap>Math.abs(sweep)+N)continue;
   const value=c.c[j]+c.r*(from[j]*Math.cos(th)+up[j]*Math.sin(th));
   box.min[j]=Math.min(box.min[j],value);
   box.max[j]=Math.max(box.max[j],value);
  }
 }
 return true;
}
function sum(box){
 if(!box.min.every(Number.isFinite)||!box.max.every(Number.isFinite))return null;
 const mid=box.min.map((x,i)=>(x+box.max[i])/2);
 const d=box.max.map((x,i)=>x-box.min[i]);
 return [mid,L(...d),Math.max(...d)];
}

const {execFileSync}=require('node:child_process');
const K=JSON.parse(execFileSync('xz',['-dc',evidence],{maxBuffer:5*1024*1024}));
const hash='118a3cb020176df010d601ce87296bcb383ce4a672756d0b0c70b0a7a6f5c56d';
const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
const byName=new Map(),hit=[],totals={nativePlaneLoopComparisons:0};
const inc=(k,n=1)=>{totals[k]=(totals[k]??0)+n;};

function scopes(all){
 for(const [d,i,a,z,own,nxt,form,[o,q]] of K.records){
  const s=map.streams[i],raw=Buffer.from(all[s.name]);
  if(s.type!=='Config-N-ResolvedFeatures'||d!==hash.slice(0,8)||o<0||q+32>z||
     !raw.subarray(o,o+32).equals(raw.subarray(q,q+32)))throw Error('wrong contour scope');
  const values=[0,8,16,24].map(dt=>raw.readDoubleLE(o+dt));
  if(!byName.has(s.name))byName.set(s.name,[]);
  byName.get(s.name).push([i,a,own,nxt,values]);
 }
}
function measure(parsed,stage,name,section){
 const G=byName.get(name);
 let M;
 if(!parsed.nodes.some(x=>x.type===12))return;
 if(topology(parsed).errors.length){inc('uncheckedTopology');return;}
 try{M=build(parsed);}catch{inc('unsupportedNativeBuild');return;}
 inc('builtStates');
 const A=new Map(parsed.nodes.map(x=>[x.index,x])),feature=new Map(),atom=new Map();
 for(const n of parsed.nodes){
  if(n.type!==81)continue;
  const D=A.get(n.values.definition),k=A.get(D?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
  const r=n.values.fields.flatMap(i=>A.get(i)?.type===82?Array.from(A.get(i).values.values):[]);
  if(r.length===1)(k==='ATOM_ID_2001'?atom:feature).set(n.values.owner,r[0]);
 }
 for(const f of M.faces){
  if(f.surface.type!=='plane')continue;
  for(const [loop,L] of f.loops.entries()){
   const box=fresh();
   if(!L.coedges.length||!L.coedges.every(x=>extendEdge(box,M,M.edges.get(x.edge))))continue;
   const bounds=sum(box);
   if(!bounds)continue;
   inc('nativePlanarLoops');
   for(const [i,off,own,nxt,E] of G){
    inc('boxLoopComparisons');
    const c=L.coedges.length;
    const err=[Math.hypot(...sub(E.slice(0,3),bounds[0])),Math.abs(E[3]-bounds[1])];
    const planeError=Math.abs(dot(sub(E.slice(0,3),f.surface.p),f.surface.n));
    if(planeError<=T)inc('nativePlaneLoopComparisons');
    if(planeError<=T&&err.every(e=>e<=T)){
     hit.push([i,off,own,nxt,stage,section,atom.get(f.body)??null,feature.get(f.body)??null,f.id,loop,c,...err]);
    }
   }
  }
 }
}
let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const r=p.join(root,folder);
 for(const file of fs.readdirSync(r,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(r,file));
  if(createHash('sha256').update(bytes).digest('hex')!==hash)continue;
  if(found)continue;
  found=true;
  const all=streams(bytes);
  scopes(all);
  for(const name of byName.keys()){
   const k=name.replace(/-ResolvedFeatures$/,'-Partition');
   if(!all[k]){inc('missingPartition');continue;}
   const R=sections(all[k],0);
   if(R.error){inc('badSections');continue;}
   inc('configurations');
   for(const [j,s] of R.out.entries()){
    if(s.kind!=='partition')continue;
    const b=Buffer.from(s.body),parsed=xt.parse(b,true);
    if(parsed.error){inc('parseErrors');continue;}
    measure(parsed,'final',name,j);
    const next=R.out[j+1];
    if(next?.kind==='deltas'){
     const q=delta(Buffer.from(next.body),{bytes:b,parsed},xt,(now,nodes)=>
       measure({...parsed,nodes:[...nodes.values()]},now.id,name,j));
     if(q.error||Object.keys(q.mismatch??{}).length)throw Error('incomplete native history replay');
    }
   }
  }
 }
}
if(!found)throw Error('missing original fixture');
if(totals.configurations!==25||totals.boxLoopComparisons!==14586||hit.length)throw Error('native comparison changed');
console.log(JSON.stringify({totals,hits:hit},null,2));
