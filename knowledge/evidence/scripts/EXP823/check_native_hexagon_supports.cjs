'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',[p.join(__dirname,'read_procedural_hexagons.py'),root,maps,'-']));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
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
    const meta=g.id===905?[26,46,101]:g.id===904?[47,53,102]:null;
    if(!meta)return;
    const [scope,owner,atom]=meta,P={...parsed,nodes:[...live.values()]};
    if(topology(P).errors.length)throw Error('bad native topology');
    const [atoms,mods]=attrs(P), M=build(P);
    const F=M.faces.filter(f=>mods.get(f.body)===owner&&atoms.get(f.body)===atom);
    if(F.length!==(owner===46?12:18))throw Error('wrong owner body');
    const results=[];
    let shifted=0;
    for(const [sk,j,Q] of K.shape)if(sk===scope){
     for(let k=0;k<Q.length;k++){
      const a=Q[k],c=Q[(k+1)%Q.length],d=c.map((v,l)=>v-a[l]);
      const h=Math.hypot(...d),n=[d[1]/h,-d[0]/h];
      const candidates=F.filter(f=>f.surface.type==='plane'&&
        Math.abs(Math.abs(f.surface.n[0]*n[0]+f.surface.n[1]*n[1])-1)<1e-10);
      const gap=(f,t=0)=>Math.abs(f.surface.n[0]*(a[0]+t*n[0]-f.surface.p[0])+
                                     f.surface.n[1]*(a[1]+t*n[1]-f.surface.p[1]));
      for(const t of [-1e-6,1e-6])shifted+=candidates.filter(f=>gap(f,t)<=1e-9).length;
      const match=candidates.filter(f=>gap(f)<=1e-9).map(f=>{
       if(f.loops.length!==1)throw Error('expected one lateral trim loop');
       const XY=loop(M,f.loops[0]);
       if(!XY)throw Error('expected straight lateral trim edges');
       const t=XY.map(([x,y])=>((x-a[0])*d[0]+(y-a[1])*d[1])/(h*h));
       return {face:f.id,gapMetres:gap(f),fraction:[Math.min(...t),Math.max(...t)],
               capLevels:[Math.min(...XY.map(v=>v[2])),Math.max(...XY.map(v=>v[2]))]};
      });
      results.push([j,k,match]);
     }
    }
    result.push({state:g.id,owner,atom,faces:F.length,shifted,results});

   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native history replay stopped: '+JSON.stringify({error:q.error,mismatch:q.mismatch}));
  }
  if(result.length!==2)throw Error('missing distinct owner states');
  for(const r of result){
   const n=r.results.filter(q=>q[2].length===1).length;
   if(r.shifted||r.results.length!==18||n!==(r.owner===53?2:0))throw Error('wrong support counts');
  }
  console.log(JSON.stringify(result));

 }
}
if(!found)throw Error('missing original file');
