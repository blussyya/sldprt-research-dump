'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_copied_trim_paths.py'),root,maps,'-']));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const TOL=1e-9;
const mat=(R,p)=>R.map(row=>row.reduce((v,w,k)=>v+w*p[k],0));
const R=[0,3,6].map(j=>K.R.slice(j,j+3));
const Rt=[0,1,2].map(j=>R.map(v=>v[j]));
const dist=(a,b)=>Math.hypot(...a.map((v,k)=>v-b[k]));
const align=(P,Q)=>{
 if(P.length!==Q.length)return Infinity;
 return Math.min(...[Q,[...Q].reverse()].flatMap(A=>A.map((_,j)=>
  Math.max(...P.map((v,k)=>dist(v,A[(j+k)%A.length]))))));
};
function evaluate(loops,sign,pose,offset=0){
 const transform=([u,v],w)=>{
  const r=[u,v,w+offset],local=r.map((v,i)=>v-K.t[i]);
  return pose==='transpose'?mat(Rt,local):
    pose==='worldShift'?mat(R,r).map((v,i)=>v-K.t[i]):mat(R,local);
 };
 let maximum=0;
 function lookup(P){
  let min=Infinity;
  const found=[];
  for(const [face,Q] of loops){
   const e=align(P,Q);min=Math.min(min,e);
   if(e<=TOL)found.push([face,e]);
  }
  if(found.length>1)throw Error('multiple native loops at one predicted loop');
  if(found.length)maximum=Math.max(maximum,found[0][1]);
  return {nearestMetres:min,match:found[0]??null};
 }
 const paths=K.shape.map(P=>{
  const L0=P.map(q=>transform(q,0)),L1=P.map(q=>transform(q,sign*K.depth));
  const wall=L0.map((v,j)=>{
   const k=(j+1)%L0.length;
   return lookup([v,L0[k],L1[k],L1[j]]);
  });
  return {near:lookup(L0),far:lookup(L1),wall};
 });
 return {maximumMetres:maximum,paths};
}
function attrs(P){
 const N=new Map(P.nodes.map(x=>[x.index,x])),atoms=new Map(),mods=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length===1)(k==='ATOM_ID_2001'?atoms:mods).set(n.values.owner,v[0]);
 }
 return [atoms,mods];
}

function loop(M,L){
 const P=[];
 for(const {edge,sense} of L.coedges){
  const e=M.edges.get(edge);
  if(e?.curve?.type!=='line'||!e.v||e.v.some(i=>!i))return null;
  P.push(M.vertices.get(e.v[sense?0:1]).p);
 }
 return P;
}

let found=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(raw).digest('hex');
  if(found||h!==K.file)continue;
  found=true;
  const all=streams(raw),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
  const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(R.error)throw Error('bad framing');
  const result=[];
  for(const [i,u] of R.out.entries()){
   const latter=R.out[i+1];
   if(u.kind!=='partition'||latter?.kind!=='deltas')continue;
   const bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true);
   if(parsed.error)throw Error('bad partition');
   const q=delta(Buffer.from(latter.body),{bytes,parsed},XT,(g,live)=>{
    if(g.id!==42386)return;
    const P={...parsed,nodes:[...live.values()]};
    if(topology(P).errors.length)throw Error('bad native topology');
    const [atoms,mods]=attrs(P),M=build(P),F=M.faces.filter(f=>mods.get(f.body)===485);
    if(F.length!==114||new Set(F.map(f=>f.body)).size!==1)throw Error('wrong owner body');
    const loops=F.filter(f=>f.surface.type==='plane').flatMap(f=>
      f.loops.map(L=>[f.id,loop(M,L)]).filter(q=>q[1]));
    const main=evaluate(loops,-1,'local');
    const controls=[evaluate(loops,1,'local'),evaluate(loops,-1,'transpose'),
                    evaluate(loops,-1,'worldShift'),evaluate(loops,-1,'local',1e-6)];
    function full(v){return v.paths.filter(q=>q.near.match&&q.far.match&&q.wall.every(w=>w.match)).length;}
    if(full(main)!==3||controls.some(v=>full(v))||main.paths[3].near.match||main.paths[3].far.match
        ||main.paths[3].wall.some(v=>v.match))throw Error('wrong set of reconstructed cuts');
    const faces=new Set(main.paths.flatMap(q=>[q.near,q.far,...q.wall]).flatMap(q=>q.match?[q.match[0]]:[]));
    if(faces.size!==16)throw Error('wrong incident face count');
    result.push({state:g.id,atom:atoms.get(F[0].body),feature:485,bodyFaces:F.length,
                matchedFaces:faces.size,main,completeControlMatches:controls.map(full)});

   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native history replay stopped: '+JSON.stringify({error:q.error,mismatch:q.mismatch}));
  }
  if(result.length!==1)throw Error('missing unique owner state');
  console.log(JSON.stringify(result[0]));

 }
}
if(!found)throw Error('missing original file');
