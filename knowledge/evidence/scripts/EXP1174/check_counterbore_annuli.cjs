'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,predictions]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),{interval}=require(reader+'/src/brep/compare');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const localRings=process.argv.includes('--local-ring-charts');
const tau=Math.PI*2, eps=1e-9, epsAngle=1e-9, W=new Map(), report=[];
const bump=(m,k,n=1)=>{m[k]=(m[k]??0)+n;};
for(const q of JSON.parse(fs.readFileSync(predictions)).rows){
 if(!W.has(q.file))W.set(q.file,new Map());
 const a=W.get(q.file);
 if(!a.has(q.stream))a.set(q.stream,[]);
 a.get(q.stream).push(q);
}
const wrap=t=>(t%tau+tau)%tau;
function polar(p,C,u,v){
 const d=G.sub(p,C);
 return wrap(Math.atan2(G.dot(d,v),G.dot(d,u)));
}
const base=c=>c?.type==='trimmed'?base(c.basis):c;
function circleLoop(loop,M,center,N,radius){
 const ranges=[],ids=[];
 let gap=0,overlap=0,position=0,radii=0,direction=0;
 const trial=G.cross(N,[1,0,0]),u=G.unit(G.norm(trial)>.1?trial:G.cross(N,[0,1,0])),v=G.cross(N,u);
 for(const fin of loop.coedges){
  const edge=M.edges.get(fin.edge);
  if(base(edge?.curve)?.type!=='circle')return {why:'noncircle'};
  const I=interval(edge,M.vertices);
  if(I?.c?.type!=='circle')return {why:'noncircle'};
  const D=I.c,d=G.dist(D.c,center),r=Math.abs(D.r-radius),n=G.norm(G.cross(D.n,N));
  position=Math.max(position,d);radii=Math.max(radii,r);direction=Math.max(direction,n);
  if(d>eps||r>eps||n>1e-10)return {why:'differentRing'};
  const width=I.t1-I.t0;
  if(!(width>0)||width>tau+epsAngle)return {why:'invalidAngularSpan'};
  const a=polar(G.curvePoint(D,G.dot(D.n,N)>0?I.t0:I.t1),center,u,v);
  if(width>=tau-epsAngle)ranges.push([0,tau]);
  else if(a+width<=tau)ranges.push([a,a+width]);
  else ranges.push([a,tau],[0,a+width-tau]);
  ids.push(fin.edge);
 }
 let t=0;
 for(const [a,b]of ranges.sort((x,y)=>x[0]-y[0])){
  gap=Math.max(gap,a-t);overlap=Math.max(overlap,t-a);t=Math.max(t,b);
 }
 gap=Math.max(gap,tau-t);
 if(gap>epsAngle||overlap>epsAngle)return {why:'incompleteOrOverlappingRing'};
 return {position,radii,direction,gap,overlap,ids:ids.sort((a,b)=>a-b)};
}
function named(parsed,scope){
 const N=new Map(parsed.nodes.map(a=>[a.index,a])),H=new Map();
 for(const n of parsed.nodes){
  if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
  if(f?.type!==14||w?.length!==6||w[0]!==49)continue;
  const owner=w[1],stamp=w[2]>>>0,sub=w[4],slot=w[5],face=f.values.node_id??f.index;
  const body=N.get(f.values.shell||f.values.front_shell)?.values.body;
  for(const q of scope.get([owner,stamp,slot].join(':'))??[]){
   if(!H.has(q.at))H.set(q.at,[]);
   H.get(q.at).push({body,face,sub,outer:q.first===sub&&q.targets.some(([b,f])=>b===body&&f===face)});
  }
 }
 return H;
}
function compare(parsed,rows,scope,stage){
 const H=named(parsed,scope);
 if(![...H.values()].some(w=>w.some(z=>z.outer)))return;
 let M;
 try{M=build(parsed);}catch{return;}
 const F=new Map(M.faces.map(f=>[f.id,f])),edgeFaces=new Map();
 const edgeIds=f=>[...new Set(f.loops.flatMap(l=>l.coedges.map(x=>x.edge)))];
 for(const f of M.faces)for(const e of edgeIds(f)){
  if(!edgeFaces.has(e))edgeFaces.set(e,new Set());
  edgeFaces.get(e).add(f.id);
 }
 for(const q of rows){
  const carries=H.get(q.at)??[];
  for(const a of carries.filter(f=>f.outer)){
   const f=F.get(a.face);
   if(f?.surface.type!=='cylinder')continue;
   if(Math.abs(f.surface.r-q.outer)>eps||
      G.norm(G.cross(f.surface.a,q.normal))>1e-10||
      G.norm(G.cross(G.sub(f.surface.p,q.center),q.normal))>eps)continue;
   q.exacts.add([stage[0],a.body,a.face].join(':'));
   const near=new Set(edgeIds(f).flatMap(e=>[...(edgeFaces.get(e)??[])]).filter(i=>i!==f.id));
   for(const id of near){
    const ledge=F.get(id),s=ledge?.surface;
    if(s?.type!=='plane'||G.norm(G.cross(s.n,q.normal))>1e-10)continue;
    const offset=G.dot(G.sub(s.p,q.center),q.normal);
    if(Math.abs(offset-1e-6)<=eps||Math.abs(offset+1e-6)<=eps)q.shiftPlanes.add(id);
    const location=Math.abs(offset);
    if(location>eps)continue;
    const key=[stage[0],a.body,a.face,id].join(':');
    q.planes.add(key);
    if(ledge.loops.length!==2){q.nonannular.set(key,'loopCount:'+ledge.loops.length);continue;}
    const rings=ledge.loops.map(l=>({
     outer:circleLoop(l,M,q.center,q.normal,q.outer),
     inner:circleLoop(l,M,q.center,q.normal,q.inner)
    }));
    const matches=rings.map((r,k)=>({o:r.outer,i:rings[1-k].inner})).filter(r=>!r.o.why&&!r.i.why);
    if(matches.length!==1){q.nonannular.set(key,rings.flatMap(r=>[r.outer.why??'outer',r.inner.why??'inner']).join(':'));continue;}
    const {o,i}=matches[0],outerEdges=new Set(edgeIds(f));
    if(o.ids.some(e=>!outerEdges.has(e))){q.disjointOuter.add(key);continue;}
    const inside=new Set(i.ids.flatMap(e=>[...(edgeFaces.get(e)??[])]));
    const partners=carries.filter(a1=>a1.body===a.body&&a1.face!==a.face&&inside.has(a1.face)&&
                                 F.get(a1.face)?.surface.type==='cylinder');
    const namedSmaller=partners.filter(y=>Math.abs(F.get(y.face).surface.r-q.inner)<=eps);
    const wrongRadius=ledge.loops.some(l=>!circleLoop(l,M,q.center,q.normal,q.inner+1e-6).why);
    const sent={shoulderFace:id,shoulderDisplayId:ledge.displayId??null,
      outerFace:a.face,outerDisplayId:f.displayId??null,
      innerFaces:namedSmaller.map(x=>[x.face,x.sub,F.get(x.face)?.displayId??null]),
      outerEdges:o.ids,innerEdges:i.ids,partitionIndex:stage[0],firstReplay:stage[1],
      centreResidualMetres:Math.max(o.position,i.position),levelResidualMetres:location,
      radiusResidualMetres:Math.max(o.radii,i.radii),maxAngularGapRad:Math.max(o.gap,i.gap),
      maxAngularOverlapRad:Math.max(o.overlap,i.overlap),wrongRadius,
      outwardMatchesEntry:G.dot(s.n,q.normal)*(ledge.sameSense?1:-1)>0};
    if(localRings){
     const ring=(z,face)=>z.ids.map(id=>{
      const b=M.edges.get(id),k=interval(b,M.vertices),c=k.c;
      const fin=face.loops.flatMap(l=>l.coedges).find(w=>w.edge===id);
      return {id,center:c.c,normal:c.n,x:c.x,radius:c.r,t0:k.t0,t1:k.t1,
       edgeSense:b.sameSense,faceSense:fin?.sense};
     });
     sent.privateRingChart={normal:q.normal,planeX:s.x,planePoint:s.p,
       inner:ring(i,ledge),outer:ring(o,ledge)};
    }
    q.matches.set(key,q.matches.get(key)??sent);
   }
  }
 }
}
function scopeOf(src){
 const L=new Map();
 for(const q of src){
  const k=[q.owner,q.stamp,q.slot].join(':');
  if(!L.has(k))L.set(k,[]);
  L.get(k).push(q);
 }
 return L;
}
const init=q=>({...q,exacts:new Set(),planes:new Set(),shiftPlanes:new Set(),nonannular:new Map(),disjointOuter:new Set(),matches:new Map()});
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(bytes).digest('hex'),X=W.get(h.slice(0,8));
 if(!X)continue;
 W.delete(h.slice(0,8));
 const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(bytes,codec);
 for(const [i,values]of X){
  const stem=index.streams.find(s=>s.id===i).name,b=Ss[stem.replace(/-ResolvedFeatures$/,'-Partition')]??Ss[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const Q=values.map(init),S=scopeOf(Q);
  const parts=P.sections(b,0,codec).out;
  for(const [j,a]of parts.entries()){
   if(a.kind!=='partition')continue;
   const raw=Buffer.from(a.body),parsed=XT.parse(raw,true);
   if(parsed.error)continue;
   compare(parsed,Q,S,[j,null]);
   const more=parts[j+1];
   if(more?.kind!=='deltas')continue;
   const trial=values.map(init),T=scopeOf(trial);
   const r=delta(Buffer.from(more.body),{bytes:raw,parsed},XT,(g,live)=>compare({...parsed,nodes:[...live.values()]},trial,T,[j,g.id]));
   if(r.error||Object.keys(r.mismatch??{}).length)continue;
   for(const [j,t]of trial.entries()){
    for(const k of ['exacts','planes','shiftPlanes','disjointOuter'])for(const x of t[k])Q[j][k].add(x);
    for(const [k,v]of t.nonannular)if(!Q[j].nonannular.has(k))Q[j].nonannular.set(k,v);
    for(const [k,v]of t.matches)if(!Q[j].matches.has(k))Q[j].matches.set(k,v);
   }
  }
  report.push(...Q.map(q=>({file:q.file,code:q.code,stream:q.stream,owner:q.owner,at:q.at,slot:q.slot,depthMetres:q.depth,
    innerRadiusMetres:q.inner,outerRadiusMetres:q.outer,outerCandidates:q.exacts.size,
    planeCandidates:q.planes.size,shiftedPlanes:q.shiftPlanes.size,
    nonannular:[...q.nonannular].map(([k,v])=>[k.split(':').map(Number),v]),disjointOuter:q.disjointOuter.size,
    matches:[...q.matches.values()]})));
 }
}
if(W.size)throw Error('fixture missing');
const counts={};
for(const q of report){
 bump(counts,'namedPredictions');
 if(q.outerCandidates)bump(counts,'nativeOuterCylinders');
 if(q.planeCandidates)bump(counts,'sameHeightPlanes');
 if(q.matches.length)bump(counts,'completeAnnulus');
 if(q.matches.length===1)bump(counts,'uniqueAnnulus');
 if(q.nonannular.length)bump(counts,'nonannular');
 if(q.shiftedPlanes)bump(counts,'shiftedPlaneAlsoFits');
 if(q.disjointOuter)bump(counts,'wrongOuterOwnership');
 if(q.matches.some(v=>v.innerFaces.length))bump(counts,'namedInnerCylinder');
 if(q.matches.some(v=>v.wrongRadius))bump(counts,'wrongRadiusAlsoFits');
 if(q.matches.some(v=>v.outwardMatchesEntry))bump(counts,'outwardMatchesEntry');
}
console.log(JSON.stringify({counts,report},null,1));
