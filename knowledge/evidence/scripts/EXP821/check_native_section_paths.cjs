'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,expected]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_stop_section_paths.py'),root,maps,expected,'-']));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
function matchLoop(P,Q){
 if(P.length!==Q.length)return Infinity;
 const d=(a,b)=>Math.hypot(...a.map((v,k)=>v-b[k]));
 return Math.min(...Q.map((_,j)=>Math.max(...P.map((a,i)=>d(a,Q[(i+j)%Q.length])))));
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
  if(found||h!==K.part)continue;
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
    if(![7147,7424].includes(g.id))return;
    const P={...parsed,nodes:[...live.values()]};
    if(topology(P).errors.length)throw Error('bad native topology');
    const [atoms,mods]=attrs(P),M=build(P),F=M.faces.filter(f=>atoms.get(f.body)===(g.id===7147?122:101)&&mods.get(f.body)===(g.id===7147?57:39));
    if(F.length!==(g.id===7147?148:34))throw Error('wrong raised body');
    const match=K.geometry.map(([region,j,points])=>{
     const candidates=[];
     for(const f of F){
      if(f.surface.type!=='plane'||f.loops.length!==1)continue;
      const Q=loop(M,f.loops[0]);if(!Q)continue;
      const a=matchLoop(points,Q),b=matchLoop([...points].reverse(),Q);
      if(Math.min(a,b)<=1e-9)candidates.push({face:f.id,a:Number.isFinite(a)?a:null,b:Number.isFinite(b)?b:null});
     }
     if(candidates.length>1)throw Error('ambiguous cap');
     return [region,j,candidates[0]??null];
    });
    result.push({state:g.id,feature:g.id===7147?57:39,body:g.id===7147?122:101,totalFaces:F.length,match});
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native history replay stopped: '+JSON.stringify({error:q.error,mismatch:q.mismatch}));
  }
  const A=result.find(r=>r.state===7147),B=result.find(r=>r.state===7424);
  if(!A||!B||result.length!==2)throw Error('missing unique raised and prior body states');
  if(A.match.length!==37||A.match.some(q=>!q[2])||B.match.some(q=>q[2]))throw Error('unexpected cap matches');
  console.log(JSON.stringify({raised:A,prior:B}));
 }
}
if(!found)throw Error('missing original file');
