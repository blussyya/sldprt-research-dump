'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,stamped,scalarProof,placementCheck,localPoses]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const W=new Map(),out=[],sourcePoints=new Map(),placementIndex=new Map();
for(const r of JSON.parse(fs.readFileSync(placementCheck)).candidates){
 const direct=r.matched.filter(x=>x.eqSlot);
 const flipped=r.alternate.filter(x=>x.mode==='flipU');
 const modes=direct.length?direct.map(x=>[x.child,x.slot,false]):flipped.map(x=>[x.child,x.slot,true]);
 if(modes.length)placementIndex.set([r.file,r.stream,r.at].join(':'),modes);
}
for(const r of JSON.parse(fs.readFileSync(localPoses)).rows){
 const key=[r.file,r.stream,r.nameAt].join(':');
 for(const [child,slot,flipped]of placementIndex.get(key)??[]){
  if(child!==r.child)continue;
  const x=r.samples.find(a=>a[0]===slot);
  if(!x)continue;
  const q=flipped?x[4][0]:x[3];
  if(!sourcePoints.has(key))sourcePoints.set(key,new Map());
  sourcePoints.get(key).set([...q,...r.normal].join(':'),{normal:r.normal,point:q,child,slot,flipped});
 }
}
const Q=new Map();
for(const r of JSON.parse(fs.readFileSync(scalarProof)).rows){
 const [h,i,c,o,at,kind,role,child,off,v,diam,read,pass,face]=r;
 if(!pass||role.startsWith('nearCountersink'))continue;
 const k=[h,i,at].join(':');
 if(!Q.has(k))Q.set(k,new Map());
 Q.get(k).set(face,role);
}
for(const r of JSON.parse(fs.readFileSync(stamped)).rows){
 const [h,i,code,at,owner,[kind,point],n,faces,tags,stamp]=r;
 const diameterProof=Q.get([h,i,at].join(':'));
 if(!diameterProof)continue;
 if(!W.has(h))W.set(h,new Map());
 const X=W.get(h);
 if(!X.has(i))X.set(i,[]);
 X.get(i).push({h,i,code,at,owner,kind,point,faces:faces.filter(([,face])=>diameterProof.has(face)),
                stamp,roles:diameterProof,sourcePoints:[...(sourcePoints.get([h,i,at].join(':'))?.values()??[])],states:0,levels:new Map()});
}
function nativeIds(nodes,lookup){
 const N=new Map(nodes.map(n=>[n.index,n])),H=new Map();
 for(const a of nodes){
  if(a.type!==81||N.get(N.get(a.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(a.values.owner),w=N.get(a.values.fields[2])?.values?.values;
  if(f?.type!==14||w?.length!==6||w[0]!==49)continue;
  const face=f.values.node_id??f.index,body=N.get(f.values.shell||f.values.front_shell)?.values.body;
  const refs=lookup.get([w[1],w[2]>>>0,w[4],w[5]].join(':'))??[];
  for(const q of refs){
   if(!q.faces.some(([b,f])=>f===face&&b===body))continue;
   if(!H.has(q.at))H.set(q.at,[]);
   H.get(q.at).push([body,face]);
  }
 }
 return H;
}
const base=c=>c?.type==='trimmed'?base(c.basis):c;
function compare(parsed,refs,lookup,stage){
 const H=nativeIds(parsed.nodes,lookup);
 if(!H.size)return;
 let M;
 try{M=build(parsed);}catch{return;}
 const F=new Map(M.faces.map(f=>[f.id,f])), neighbours=new Map();
 for(const f of M.faces)for(const id of new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))){
  if(!neighbours.has(id))neighbours.set(id,new Set());
  neighbours.get(id).add(f.id);
 }
 for(const q of refs)for(const [body,face] of H.get(q.at)??[]){
  const f=F.get(face),s=f?.surface;
  if(s?.type!=='cylinder')continue;
  q.states++;
  const ends=[],vertices=[],circ=[],cap=[],vertexLevels=[];
  for(const id of new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))){
   const e=M.edges.get(id),c=base(e?.curve);
   for(const at of e?.v??[]){
    const V=M.vertices.get(at)?.p;
    if(V)vertices.push(G.dot(G.sub(V,s.p),s.a));
   }
   for(const neighbour of neighbours.get(id)??[]){
    if(neighbour===face)continue;
    const plane=F.get(neighbour)?.surface;
    if(plane?.type!=='plane'||G.norm(G.cross(plane.n,s.a))>1e-10)continue;
    const t=G.dot(G.sub(plane.p,s.p),s.a);
    if(!cap.some(s=>Math.abs(s-t)<=1e-9))cap.push(t);
   }
   if(c?.type!=='circle'||G.norm(G.cross(c.n,s.a))>1e-10||Math.abs(c.r-s.r)>1e-9||
      G.norm(G.cross(G.sub(c.c,s.p),s.a))>1e-9)continue;
   const t=G.dot(G.sub(c.c,s.p),s.a);
   if(!circ.some(s=>Math.abs(s-t)<=1e-9))circ.push(t);
  }
  for(const t of vertices)if(!vertexLevels.some(u=>Math.abs(t-u)<=1e-9))vertexLevels.push(t);
  for(const t of [...circ,...cap]){
   if(ends.some(u=>Math.abs(u-t)<=1e-9))continue;
   ends.push(t);
  }
  ends.sort((a,b)=>a-b);
  if(ends.length!==2||
     vertices.some(t=>t<ends[0]-1e-9||t>ends[1]+1e-9))continue;
  const span=ends[1]-ends[0];
  const sources=[];
  for(const q0 of q.sourcePoints){
   if(G.norm(G.cross(q0.normal,s.a))>1e-10||G.norm(G.cross(G.sub(q0.point,s.p),s.a))>1e-9)continue;
   const sign=G.dot(q0.normal,s.a),base=G.dot(G.sub(s.p,q0.point),q0.normal);
   const bounds=ends.map(t=>base+sign*t).sort((a,b)=>a-b);
   sources.push({child:q0.child,slot:q0.slot,flipped:q0.flipped,limitsMetres:bounds});
  }
  const key=[body,face,span,...sources.flatMap(q=>q.limitsMetres)].join(':');
  if(!q.levels.has(key))q.levels.set(key,{role:q.roles.get(face),body,face,spanMetres:span,
    capPlaneLevels:cap.length,circleLevels:circ.length,vertexLevels:vertexLevels.length,vertexCount:vertices.length,
    sources,firstStage:stage,stages:[],deviationMetres:Math.max(0,...vertices.map(t=>Math.min(Math.abs(t-ends[0]),Math.abs(t-ends[1])))),states:0});
  q.levels.get(key).states++;
  q.levels.get(key).stages.push(stage);
 }
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(bytes).digest('hex'),X=W.get(h.slice(0,8));
 if(!X)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(bytes,codec);
 for(const [i,Q]of X){
  const stem=M.streams.find(s=>s.id===i).name;
  const b=Ss[stem.replace(/-ResolvedFeatures$/,'-Partition')]??Ss[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  if(!b)continue;
  const Z=P.sections(b,0,codec).out,lookup=new Map();
  function add(rows){
   const L=new Map();
   for(const x of rows){
    const k=[x.owner,x.stamp,x.kind,x.point].join(':');
    if(!L.has(k))L.set(k,[]);
    L.get(k).push(x);
   }
   return L;
  }
  const L=add(Q);
  for(const [j,v]of Z.entries()){
   if(v.kind!=='partition')continue;
   const buf=Buffer.from(v.body),parsed=XT.parse(buf,true);
   if(parsed.error)continue;
   compare(parsed,Q,L,[j,null]);
   if(Z[j+1]?.kind!=='deltas')continue;
   const trial=Q.map(a=>({...a,states:0,levels:new Map()})),T=add(trial);
   const r=delta(Buffer.from(Z[j+1].body),{bytes:buf,parsed},XT,(g,V)=>compare({...parsed,nodes:[...V.values()]},trial,T,[j,g.id]));
   if(r.error||Object.keys(r.mismatch??{}).length)continue;
   for(const [k,q]of trial.entries()){
    Q[k].states+=q.states;
    for(const [key,V]of q.levels){
     if(!Q[k].levels.has(key))Q[k].levels.set(key,V);
     else{
      Q[k].levels.get(key).states+=V.states;
      Q[k].levels.get(key).stages.push(...V.stages);
     }
    }
   }
  }
  out.push({file:h.slice(0,8),stream:i,code:Q[0].code,rows:Q.map(x=>({at:x.at,owner:x.owner,kind:x.kind,
                point:x.point,states:x.states,spans:[...x.levels.values()]}))});
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(out,null,1));
