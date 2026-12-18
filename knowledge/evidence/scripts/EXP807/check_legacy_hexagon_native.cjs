'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,checked]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(fs.readFileSync(checked));
const X=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;
const dis=(a,b)=>Math.hypot(...a.map((v,j)=>v-b[j]));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];

function predict(b){
 const seed=[0,8,16].map(k=>b.readDoubleLE(K.seed+k));
 const n=[0,8,16].map(k=>b.readDoubleLE(K.seedPlaneNormal+k));
 const sides=b.readUInt32LE(K.seedSideCount[0]),diam=b.readDoubleLE(K.diameter[0]);
 if(sides!==6||diam!==K.diameter[1]||n[1]!==-1||Math.hypot(...n)!==1)
  throw Error('wrong legacy seed fields');
 const U=[1,0,0],V=cross(n,U);
 const theta=k=>k*2*Math.PI/sides; // The zero phase along +X is checked, not a general basis rule.
 const centres=K.members.map(([g,m,o])=>{
  if(b.readUInt32LE(o)!==m)throw Error('wrong legacy member');
  return [g,m,...seed.map((q,k)=>q+b.readDoubleLE(o+5+8*k))];
 });
 return {centres,seed,U,V,theta,sides,diam};
}

function ready(parsed){
 if(topology(parsed).errors.length)throw Error('open native topology');
 const V=new Map(parsed.nodes.map(n=>[n.index,n])),atoms=new Map(),mod=new Map();
 for(const n of parsed.nodes){
  if(n.type!==81)continue;
  const key=V.get(V.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(j=>V.get(j)?.type===82?Array.from(V.get(j).values.values):[]);
  if(v.length===1)(key==='ATOM_ID_2001'?atoms:mod).set(n.values.owner,v[0]);
 }
 return {M:build(parsed),atoms,mod};
}

function vertices(M,L){
 return L.coedges.map(({edge,sense})=>{
  const e=M.edges.get(edge);
  const [u,v]=e.v;
  if(e.curve.type!=='line'||u===null||v===null)throw Error('expected a straight trim');
  return M.vertices.get(sense?u:v).p;
 });
}

function ringError(A,B){
 if(A.length!==B.length)return Infinity;
 let best=Infinity;
 for(const R of [B,[...B].reverse()]){
  for(let k=0;k<R.length;k++){
   let e=0;
   for(let j=0;j<A.length;j++)e=Math.max(e,dis(A[j],R[(k+j)%R.length]));
   best=Math.min(best,e);
  }
 }
 return best;
}

function mean(W){
 return [0,1,2].map(j=>W.reduce((s,v)=>s+v[j],0)/W.length);
}

function check(S,pre,post){
 const M=post.M;
 const F=M.faces.filter(f=>post.mod.get(f.body)===43&&post.atoms.get(f.body)===102);
 const left=pre.M.faces.filter(f=>pre.mod.get(f.body)===31&&pre.atoms.get(f.body)===101);
 const C=F.filter(f=>f.surface.type==='plane'&&Math.abs(f.surface.n[1])===1&&f.loops.length===284)
          .sort((a,b)=>a.surface.p[1]-b.surface.p[1]);
 const L=left.filter(f=>f.surface.type==='plane'&&Math.abs(f.surface.n[1])===1&&f.loops.length===1)
             .sort((a,b)=>a.surface.p[1]-b.surface.p[1]);
 if(F.length!==1704||left.length!==6||C.length!==2||L.length!==2)
  throw Error('missing the old plate or the patterned body');
 const levels=L.map(f=>f.surface.p[1]);
 if(levels.some((y,j)=>Math.abs(C[j].surface.p[1]-y)>T)||Math.abs(levels[1]-S.seed[1])>T)
  throw Error('legacy seed and cap level differ');
 const qs=C.map(f=>f.loops.map(l=>({l,points:vertices(M,l)})).filter(x=>x.points.length===6)
                        .map(x=>({...x,centre:mean(x.points)})));
 const incidence=new Map();
 for(const f of F)for(const l of f.loops)for(const c of l.coedges){
  if(!incidence.has(c.edge))incidence.set(c.edge,new Set());
  incidence.get(c.edge).add(f);
 }
 if(qs.some(holes=>holes.length!==283))throw Error('wrong legacy cap hole count');
 const radii=S.diam/2, used=[new Set(),new Set()],sides=new Set();
 const ctrl={shiftedCentre:0,alternatePhase:0,shiftedDiameter:0,oppositeTranslations:0};
 let maxCentre=0,maxCap=0,maxSide=0;
 const expect=(P,level,r=radii,phase=0)=>Array.from({length:S.sides},(_,k)=>{
  const angle=S.theta(k)+phase;
  return [P[0]+r*(S.U[0]*Math.cos(angle)+S.V[0]*Math.sin(angle)),
          level,
          P[2]+r*(S.U[2]*Math.cos(angle)+S.V[2]*Math.sin(angle))];
 });
 const find=(P,j,r=radii,phase=0)=>{
  const centre=[P[0],levels[j],P[2]];
  const p=expect(P,levels[j],r,phase);
  return qs[j].filter(q=>dis(centre,q.centre)<=T&&ringError(p,q.points)<=T).map(q=>[q,p]);
 };
 const result=[];
 for(const [g,m,x,y,z] of S.centres){
  const P=[x,y,z], expected=levels.map((_,j)=>find(P,j));
  if(expected.some(v=>v.length!==1))throw Error('a legacy placement does not match both cap loops');
  const [[[lo,A]],[[hi,B]]]=expected;
  const centres=[[x,levels[0],z],[x,levels[1],z]];
  maxCentre=Math.max(maxCentre,dis(centres[0],lo.centre),dis(centres[1],hi.centre));
  maxCap=Math.max(maxCap,ringError(A,lo.points),ringError(B,hi.points));
  for(const [j,q] of [lo,hi].entries()){
   const id=q.l.coedges.map(e=>e.edge).sort((a,b)=>a-b).join(':');
   if(used[j].has(id))throw Error('legacy cap loop selected twice');
   used[j].add(id);
  }
  const below=new Set(lo.l.coedges.map(e=>e.edge));
  const sideFaces=[];
  for(const {edge} of hi.l.coedges){
   const f=[...incidence.get(edge)].filter(f=>f.id!==C[1].id);
   if(f.length!==1||f[0].surface.type!=='plane'||f[0].loops.length!==1||sides.has(f[0].id))
    throw Error('wrong legacy side face');
   const g=f[0],L=g.loops[0],lower=L.coedges.filter(e=>below.has(e.edge));
   if(lower.length!==1||L.coedges.length!==4)throw Error('legacy side does not bridge the expected caps');
   const e=M.edges.get(edge),[u,v]=e.v.map(i=>M.vertices.get(i).p);
   const hiExpected=B.map((p,j)=>[p,B[(j+1)%B.length],A[j],A[(j+1)%B.length]]);
   const edges=hiExpected.filter(([a,b])=>Math.min(Math.max(dis(a,u),dis(b,v)),Math.max(dis(a,v),dis(b,u)))<=T);
   if(edges.length!==1)throw Error('expected legacy side is ambiguous');
   const [[a,b,c,d]]=edges;
   const err=ringError([a,b,d,c],vertices(M,L));
   if(err>T)throw Error('legacy side vertices disagree');
   maxSide=Math.max(maxSide,err);
   sides.add(g.id);
   sideFaces.push(g.id);
  }
  ctrl.shiftedCentre+=find([x+1e-6,y,z],1).length;
  ctrl.alternatePhase+=find(P,1,radii,Math.PI/6).length;
  ctrl.shiftedDiameter+=find(P,1,radii+0.5e-6).length;
  ctrl.oppositeTranslations+=find([2*S.seed[0]-x,y,2*S.seed[2]-z],1).length;
  result.push([g,m,sideFaces.sort((a,b)=>a-b)]);
 }
 if(sides.size!==1698||ctrl.shiftedCentre||ctrl.alternatePhase||ctrl.shiftedDiameter||
    ctrl.oppositeTranslations!==283)
  throw Error('legacy shape controls changed');
 return {holesEachCap:283,capLoops:used[0].size+used[1].size,sideFaces:sides.size,
         maxCentreMetres:maxCentre,maxCapVertexMetres:maxCap,maxSideVertexMetres:maxSide,
         controls:ctrl,earlierState:44879,earlierAtom:101,earlierFeature:31,
         finalState:'final',finalAtom:102,finalFeature:43,matches:result};
}

let found=false;
for(const folder of ['test files new','test files original','test files online']){
 const dir=p.join(root,folder);
 for(const f of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!f.toLowerCase().endsWith('.sldprt')||f.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,f)),h=createHash('sha256').update(bytes).digest('hex');
  if(h!==K.part||found)continue;
  found=true;
  const all=streams(bytes),map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),s=map.streams[K.stream];
  if(map.version!==6000||s.type!=='Config-N-ResolvedFeatures')throw Error('wrong legacy stream');
  const prediction=predict(Buffer.from(all[s.name]));
  const raw=all[s.name.replace(/-ResolvedFeatures$/,'-Partition')];
  if(!raw)throw Error('missing legacy partition');
  const R=sections(raw,0),hits=[];
  if(R.error)throw Error('bad legacy sections');
  for(const [i,u] of R.out.entries()){
   if(u.kind!=='partition'||R.out[i+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(u.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('bad legacy partition parse');
   const post=ready(parsed);
   const e=delta(Buffer.from(R.out[i+1].body),{bytes,parsed},X,(q,live)=>{
    if(q.id===44879)hits.push(check(prediction,ready({...parsed,nodes:[...live.values()]}),post));
   });
   if(e.error||Object.keys(e.mismatch??{}).length)throw Error('incomplete legacy replay');
  }
  if(hits.length!==1)throw Error('missing unique legacy witness');
  console.log(JSON.stringify(hits[0]));
 }
}
if(!found)throw Error('missing public legacy fixture');
