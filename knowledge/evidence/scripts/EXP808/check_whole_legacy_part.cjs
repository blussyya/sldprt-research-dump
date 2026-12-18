'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,base,pattern]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(fs.readFileSync(base)),A=JSON.parse(fs.readFileSync(pattern));
if(K.part!==A.part||K.stream!==A.stream)throw Error('the base and pattern must belong to one archive');
const X=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;
const dis=(a,b)=>Math.hypot(...a.map((v,j)=>v-b[j]));

function prediction(b){
 const R=Array.from({length:9},(_,j)=>b.readDoubleLE(K.planeRef[3]+8*j));
 const V=Array.from({length:3},(_,j)=>b.readDoubleLE(K.planeRef[4]+8*j));
 const d=b.readDoubleLE(K.depth[0]);
 if(d!==K.depth[1]||b.readUInt32LE(K.mode[0])!==0||V.some(v=>v!==0))
  throw Error('unexpected legacy extrusion input');
 const n=[R[2],R[5],R[8]];
 if(Math.hypot(...n)!==1||n[1]!==1)throw Error('unexpected base extrusion normal');
 const profile=K.pointOffsets.map(q=>{
  const x=b.readDoubleLE(q),y=b.readDoubleLE(q+8);
  return V.map((t,j)=>t+R[3*j]*x+R[3*j+1]*y);
 });
 return {profile,n,d};
}

function prism(P,x=0,extra=0,reverse=false){
 const a=P.profile.map(p=>[p[0]+x,p[1],p[2]]);
 const b=a.map(p=>p.map((v,j)=>v+P.n[j]*(reverse?-P.d:P.d+extra)));
 const sides=a.map((p,j)=>[p,a[(j+1)%a.length],b[(j+1)%a.length],b[j]]);
 return [a,b,...sides];
}

function topologyRead(parsed){
 if(topology(parsed).errors.length)throw Error('open native topology');
 const V=new Map(parsed.nodes.map(n=>[n.index,n])),atoms=new Map(),mods=new Map();
 for(const n of parsed.nodes){
  if(n.type!==81)continue;
  const key=V.get(V.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(j=>V.get(j)?.type===82?Array.from(V.get(j).values.values):[]);
  if(v.length===1)(key==='ATOM_ID_2001'?atoms:mods).set(n.values.owner,v[0]);
 }
 return {M:build(parsed),atoms,mods};
}

function vertices(M,L){
 const W=[];
 for(const {edge,sense} of L.coedges){
  const e=M.edges.get(edge);
  if(!e||e.curve.type!=='line'||!e.v||e.v.some(i=>!i))return null;
  W.push(M.vertices.get(e.v[sense?0:1]).p);
 }
 return W;
}

function ring(a,b){
 if(a.length!==b.length)return Infinity;
 let best=Infinity;
 for(const q of [b,[...b].reverse()]){
  for(let i=0;i<q.length;i++){
   let e=0;
   for(let j=0;j<a.length;j++)e=Math.max(e,dis(a[j],q[(i+j)%q.length]));
   best=Math.min(e,best);
  }
 }
 return best;
}

function buildable(S,feature,atom){
 const F=S.M.faces.filter(f=>S.mods.get(f.body)===feature&&S.atoms.get(f.body)===atom);
 const groups=new Set(F.map(f=>f.body));
 if(!F.length||groups.size!==1||F.some(f=>f.surface.type!=='plane'))
  throw Error('unexpected planar native body');
 return F;
}

function fullOuter(P,F,M,needHoles){
 let max=0;
 const ids=[],outerLoops=[];
 for(const [i,q] of P.entries()){
  const candidates=[];
  for(const f of F){
   if(ids.includes(f.id)||f.loops.length!==(needHoles&&i<2?284:1))continue;
   for(const [j,l] of f.loops.entries()){
    if(l.coedges.length!==4)continue;
    const B=vertices(M,l);
    if(!B)continue;
    const e=ring(q,B);
    if(e<=T)candidates.push([f.id,j,e]);
   }
  }
  if(candidates.length!==1)return null;
  const [[id,j,e]]=candidates;
  ids.push(id);
  outerLoops.push(j);
  max=Math.max(max,e);
 }
 return {ids,outerLoops,max};
}

const holeProof=JSON.parse(execFileSync(process.execPath,[
 p.join(__dirname,'../EXP807/check_legacy_hexagon_native.cjs'),root,maps,reader,pattern
],{maxBuffer:5*1024*1024,encoding:'utf8'}));
const holeFaces=new Set(holeProof.matches.flatMap(q=>q[2]));
if(holeFaces.size!==1698||holeProof.capLoops!==566)throw Error('missing verified pattern geometry');
let found=false;
for(const folder of ['test files new','test files original','test files online']){
 const dir=p.join(root,folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!f.toLowerCase().endsWith('.sldprt')||f.includes('not-a-part'))continue;
  const data=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(data).digest('hex');
  if(h!==K.part||found)continue;
  found=true;
  const all=streams(data),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
  if(map.version!==6000||s.type!=='Config-N-ResolvedFeatures')throw Error('wrong legacy archive');
  const P=prediction(Buffer.from(all[s.name]));
  const expected=prism(P);
  const ctrl=[prism(P,1e-6),prism(P,0,1e-6),prism(P,0,0,true)];
  const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(R.error)throw Error('bad legacy sections');
  const hits=[];
  for(const [i,u] of R.out.entries()){
   if(u.kind!=='partition'||R.out[i+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(u.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('bad final legacy partition');
   const post=topologyRead(parsed),F=buildable(post,43,102);
   if(F.length!==1704)throw Error('different final face count');
   const withHoles=fullOuter(expected,F,post.M,true);
   if(!withHoles||ctrl.some(q=>fullOuter(q,F,post.M,true)))throw Error('base does not match outer final shell');
   if(withHoles.ids.some(id=>holeFaces.has(id))||F.some(f=>!withHoles.ids.includes(f.id)&&!holeFaces.has(f.id)))
    throw Error('the outer and hole faces do not cover the final body exactly once');
   const earlier=delta(Buffer.from(R.out[i+1].body),{bytes,parsed},X,(q,live)=>{
    if(q.id!==44879)return;
    const pre=topologyRead({...parsed,nodes:[...live.values()]}),G=buildable(pre,31,101);
    if(G.length!==6)throw Error('unexpected earlier face count');
    const preMatch=fullOuter(expected,G,pre.M,false);
    if(!preMatch||ctrl.some(q=>fullOuter(q,G,pre.M,false)))throw Error('base does not match earlier shell');
    const e=Math.max(withHoles.max,preMatch.max,holeProof.maxCapVertexMetres,holeProof.maxSideVertexMetres);
    hits.push({earlierBaseFaces:G.length,finalCapFaces:2,finalOuterSides:4,
        finalHoleSides:holeFaces.size,finalFaces:F.length,capLoops:holeProof.capLoops+2,
        maxVertexMetres:e,baseEarlier:preMatch,baseFinal:withHoles,baseControlsRejected:ctrl.length});
   });
   if(earlier.error||Object.keys(earlier.mismatch??{}).length)throw Error('incomplete earlier part replay');
  }
  if(hits.length!==1)throw Error('missing whole part geometry witness');
  console.log(JSON.stringify(hits[0],null,2));
 }
}
if(!found)throw Error('missing public legacy part');
