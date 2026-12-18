'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,checked]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(fs.readFileSync(checked));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;
const dis=(p,q)=>Math.hypot(...p.map((v,i)=>v-q[i]));

function predict(b){
 const R=Array.from({length:9},(_,j)=>b.readDoubleLE(K.plane[2]+8*j));
 const v=Array.from({length:3},(_,j)=>b.readDoubleLE(K.plane[3]+8*j));
 const n=[R[2],R[5],R[8]],depth=b.readDoubleLE(K.depth[0]);
 if(depth!==K.depth[1]||Math.hypot(...n)!==1||n[1]!==1||v.some(w=>w!==0))
  throw Error('wrong saved extrusion placement');
 const world=p=>{
  const x=b.readDoubleLE(p),y=b.readDoubleLE(p+8);
  return v.map((u,j)=>u+R[3*j]*x+R[3*j+1]*y);
 };
 const rows=K.caseRows.map(([i,k,at,q])=>{
  const g=at.map(world);
  if(k==='line')return {i,k,points:g};
  const [centre,rim]=g;
  return {i,k,centre,radius:dis(centre,rim)};
 });
 return {rows,n,depth};
}

function attributes(parsed){
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),atoms=new Map(),mods=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(k))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length===1)(k==='ATOM_ID_2001'?atoms:mods).set(n.values.owner,v[0]);
 }
 return [atoms,mods];
}

function ring(A,B){
 if(A.length!==B.length)return Infinity;
 let best=Infinity;
 for(const Q of [B,[...B].reverse()])for(let k=0;k<A.length;k++){
  let e=0;
  for(let j=0;j<A.length;j++)e=Math.max(e,dis(A[j],Q[(k+j)%A.length]));
  best=Math.min(best,e);
 }
 return best;
}

function loopVertices(M,L){
 const P=[];
 for(const {edge,sense} of L.coedges){
  const e=M.edges.get(edge);
  if(!e||e.curve.type!=='line'||!e.v||e.v.some(v=>!v))return null;
  P.push(M.vertices.get(e.v[sense?0:1]).p);
 }
 return P;
}

function circle(e){
 let c=e?.curve;
 while(c?.type==='trimmed')c=c.basis;
 if(c?.type!=='circle'||Math.abs(Math.abs(c.n[1])-1)>1e-10)return null;
 return c;
}

function check(P,M,F,move=0,depthShift=0,radiusShift=0){
 const outer=P.rows.filter(q=>q.k==='line');
 const round=P.rows.filter(q=>q.k==='circle');
 const levels=[0,P.depth+depthShift];
 if(outer.length!==1||round.length!==28||F.length!==34)return null;
 const a=outer[0].points.map(q=>[q[0]+move,levels[0],q[2]]);
 const b=outer[0].points.map(q=>[q[0]+move,levels[1],q[2]]);
 const use=new Set(),C=[],rings=[];
 let maxVertex=0,maxArc=0,maxSupport=0;
 for(const [j,Q] of [a,b].entries()){
  const candidates=[];
  for(const f of F){
   if(f.surface.type!=='plane'||Math.abs(Math.abs(f.surface.n[1])-1)>1e-10||
      Math.abs(f.surface.p[1]-levels[j])>T||f.loops.length!==29)continue;
   const [L]=f.loops.filter(l=>l.coedges.length===4);
   if(!L)continue;
   const B=loopVertices(M,L);
   if(!B)continue;
   const e=ring(Q,B);
   if(e<=T)candidates.push([f,e]);
  }
  if(candidates.length!==1)return null;
  const [[f,e]]=candidates;
  use.add(f.id);C.push(f);
  maxVertex=Math.max(maxVertex,e);
  const ri=[];
  for(const L of f.loops.filter(q=>q.coedges.length===1)){
   const [ed]=L.coedges;
   const c=circle(M.edges.get(ed.edge));
   if(!c)return null;
   ri.push([ed.edge,c]);
  }
  if(ri.length!==28)return null;
  rings.push(ri);
 }
 for(const [j,p] of a.entries()){
  const k=(j+1)%a.length, E=[p,a[k],b[k],b[j]],H=[];
  for(const f of F){
   if(use.has(f.id)||f.surface.type!=='plane'||f.loops.length!==1)continue;
   const v=loopVertices(M,f.loops[0]);
   if(!v)continue;
   const e=ring(E,v);
   if(e<=T)H.push([f.id,e]);
  }
  if(H.length!==1)return null;
  const [[id,e]]=H;use.add(id);maxVertex=Math.max(maxVertex,e);
 }
 const circles=[];
 for(const q of round){
  const c=q.centre,rad=q.radius+radiusShift;
  const matches=rings.map((R,k)=>R.map(([edge,b])=>{
   const e=Math.max(dis(b.c,[c[0]+move,levels[k],c[2]]),Math.abs(b.r-rad));
   return [edge,e];
  }).filter(x=>x[1]<=T));
  if(matches.some(x=>x.length!==1))return null;
  const [[[u,h]],[[v,i]]]=matches;
  const F0=F.filter(f=>f.surface.type==='cylinder'&&
     f.loops.some(l=>l.coedges.some(e=>e.edge===u))&&f.loops.some(l=>l.coedges.some(e=>e.edge===v)));
  if(F0.length!==1||use.has(F0[0].id))return null;
  const [f]=F0,S=f.surface;
  const e=Math.max(Math.abs(S.r-rad),Math.hypot(S.p[0]-c[0]-move,S.p[2]-c[2]));
  if(e>T||Math.abs(Math.abs(S.a[1])-1)>1e-10)return null;
  use.add(f.id);
  maxSupport=Math.max(maxSupport,e);
  maxArc=Math.max(maxArc,h,i);
  circles.push([q.i,f.id,u,v]);
 }
 if(use.size!==34)return null;
 return {faces:use.size,capLoops:58,circles:circles.length,maxVertexMetres:maxVertex,
         maxCircleMetres:maxArc,maxCylinderSupportMetres:maxSupport,capFaces:C.map(f=>f.id),circleMatches:circles};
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
  const prediction=predict(Buffer.from(all[s.name]));
  const R=sections(all[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(R.error)throw Error('bad partition framing');
  const results=[];
  for(const [i,u] of R.out.entries()){
   const later=R.out[i+1];
   if(u.kind!=='partition'||later?.kind!=='deltas')continue;
   const bytes=Buffer.from(u.body),parsed=XT.parse(bytes,true);
   if(parsed.error)throw Error('bad native partition');
   const q=delta(Buffer.from(later.body),{bytes,parsed},XT,(now,live)=>{
    if(now.id!==7424)return;
    const state={...parsed,nodes:[...live.values()]};
    if(topology(state).errors.length)throw Error('native topology not closed');
    const [atoms,mods]=attributes(state);
    const M=build(state),F=M.faces.filter(f=>atoms.get(f.body)===101&&mods.get(f.body)===39);
    const r=check(prediction,M,F);
    if(!r||check(prediction,M,F,1e-6)||check(prediction,M,F,0,-2*prediction.depth)||
       check(prediction,M,F,0,0,1e-6))throw Error('wrong profile or non-separating control');
    results.push({state:now.id,atom:101,feature:39,negativeControls:3,...r});
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('incomplete native history');
  }
  if(results.length!==1)throw Error('missing unique extrusion witness');
  console.log(JSON.stringify(results[0]));
 }
}
if(!found)throw Error('missing expected part');
