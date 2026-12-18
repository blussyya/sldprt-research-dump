'use strict';

// EXP-861. Pick earlier edges from stored wall and end names without fitting the later cylinders.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_fillet_body_slots.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume')),{delta}=require('../EXP659/delta_with_forks.cjs');
const {sub,dot,cross,unit,norm,add,mul}=G,T=1e-9;
const F0=p.join(root,'test files online');
const filename=fs.readdirSync(F0,{recursive:true}).find(x=>p.basename(x).startsWith(A.file.slice(0,8)));
const raw=fs.readFileSync(p.join(F0,filename));assert.equal(createHash('sha256').update(raw).digest('hex'),A.file);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const pack=P.streams(raw)[ix.streams[A.stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
const sections=P.sections(pack,0).out,want={7644:745,7998:769,8359:774};
const S=new Map();
function collect(q,id,to){
 if(!want[id])return;
 assert.deepEqual(topology(q).errors,[]);
 const M=build(q),N=new Map(q.nodes.map(x=>[x.index,x])),owners=new Map(),atoms=new Map(),names=new Map();
 for(const n of q.nodes.filter(x=>x.type===81)){
  const k=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  const a=N.get(n.values.owner);
  if(!a)continue;
  const ints=n.values.fields.flatMap(x=>N.get(x)?.type===82?[Array.from(N.get(x).values.values)]:[]);
  if(k==='LAST_BODY_MODIFYING_FEATURE_ID'&&ints[0]?.length===1)owners.set(a.index,ints[0][0]);
  if(k==='ATOM_ID_2001'&&ints[0]?.length===1)atoms.set(a.index,ints[0][0]);
  if(k==='FACE_ID_2001'&&a.type===14&&ints[0]?.length>=5){
   const f=a.values.node_id;
   if(!names.has(f))names.set(f,[]);
   names.get(f).push(ints[0]);
  }
 }
 const body=[...owners].filter(([i,r])=>r===want[id]&&atoms.get(i)===A.bodyAtom);
 assert.deepEqual(body,[[2,want[id]]]);
 const F=new Map(M.faces.filter(f=>f.body===2).map(f=>[f.id,f]));
 const E=new Map(),incident=new Map(),ends=new Map();
 for(const [i,f] of F){
  const touches=f.loops.flatMap(l=>l.coedges);
  for(const c of touches){
   if(!incident.has(c.edge))incident.set(c.edge,[]);
   incident.get(c.edge).push([i,c.sense]);
   E.set(c.edge,M.edges.get(c.edge));
   for(const vert of M.edges.get(c.edge).v??[]){
    if(!ends.has(vert))ends.set(vert,new Set());
    ends.get(vert).add(i);
   }
  }
 }
 S.set(id,{M,F,E,incident,ends,names,to});
}
for(const [j,s] of sections.entries()){
 if(s.kind!=='partition'||sections[j+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
 assert(!parsed.error);
 const out=delta(Buffer.from(sections[j+1].body),{bytes,parsed},X,(g,live)=>collect({...parsed,nodes:[...live.values()]},g.id,g.to));
 assert(!out.error&&!Object.keys(out.mismatch??{}).length);
}
const before=S.get(7644),after=S.get(7998),later=S.get(8359);
assert.equal(after.to,7644);assert.equal(later.to,7998);
const has=(W,id,t,o,s,k)=>W.names.get(id)?.some(x=>x[0]===t&&x[1]===o&&x[2]===s&&x[4]===k);
function choose(list,cap){
 const out=[];
 for(const [i,e] of before.E){
  const fs=before.incident.get(i);
  if(e.curve.type!=='line'||e.v?.length!==2||fs.length!==2)continue;
  const n=fs.find(q=>q[1]===false),p=fs.find(q=>q[1]===true);
  if(!n||!p||!has(before,n[0],83,A.source,A.sourceStamp,list[0])||!has(before,p[0],83,A.source,A.sourceStamp,list[1]))continue;
  if(cap>=0&&!e.v.some(v=>[...before.ends.get(v)].some(f=>has(before,f,81,A.source,A.sourceStamp,cap))))continue;
  out.push({i,walls:[n[0],p[0]],e});
 }
 return out;
}
function project(e,f){
 const [P,Q]=e.e.v.map(i=>before.M.vertices.get(i).p),u=unit(sub(Q,P));
 const [n,a]=e.walls.map(i=>before.F.get(i).surface.n),c=f.surface;
 assert.equal(c.type,'cylinder');assert(Object.is(c.r,A.radius));
 const q=dot(n,a),d=1-q*q;
 assert(d>1e-6&&Math.abs(Math.abs(dot(u,c.a))-1)<1e-12);
 const values=[];
 for(const x of [-1,1])for(const y of [-1,1]){
  const H=add(P,add(mul(n,A.radius*(x-y*q)/d),mul(a,A.radius*(y-x*q)/d)));
  const err=sub(c.p,H),error=norm(sub(err,mul(u,dot(err,u))));
  values.push({error,sign:[x,y],centre:H});
 }
 const wanted=values[0],others=values.slice(1);
 assert.deepEqual(wanted.sign,[-1,-1]);
 return {u,centre:wanted.centre,normals:[n,a],old:[dot(P,u),dot(Q,u)].sort((p,q)=>p-q),axisError:wanted.error,
         otherOffsetError:Math.min(...others.map(x=>x.error)),sign:wanted.sign};
}
const results=[];
for(const row of A.permuted){
 const ids=[...after.F.keys()].filter(i=>has(after,i,72,A.feature,A.stamp,row.key));
 assert.equal(ids.length,1);
 const [i]=ids;
 assert(!before.F.has(i)&&has(later,i,72,A.feature,A.stamp,row.key));
 assert.equal([...after.F.keys()].filter(i=>has(after,i,72,A.feature,A.stamp+1,row.key)).length,0);
 const unique=choose(row.walls,row.cap),two=choose(row.walls,-1);
 const replaced=choose(row.walls,1-row.cap),wrong=choose([...row.walls].reverse(),row.cap);
 assert.equal(unique.length,1);assert.equal(two.length,2);assert.equal(replaced.length,1);assert.equal(wrong.length,0);
 const [J]=unique,[bad]=replaced;
 assert.notEqual(J.i,bad.i);
 assert(!A.records.some(x=>x[1]===J.i));
 const f=after.F.get(i),numbered=f.loops.flatMap(l=>l.coedges.map(e=>e.edge));
 const walls=numbered.filter(e=>after.E.get(e).curve.type==='line').flatMap(e=>after.incident.get(e).map(x=>x[0]).filter(k=>k!==i)).sort((p,q)=>p-q);
 assert.deepEqual(walls,[...J.walls].sort((p,q)=>p-q));
 const a0=project(J,f),badAxis=project(bad,f);
 const corners=a0.normals.flatMap(n=>a0.old.map(t=>add(add(a0.centre,mul(n,A.radius)),mul(a0.u,t-dot(a0.centre,a0.u)))));
 const V=[...new Set(numbered.flatMap(e=>after.E.get(e).v??[]))].map(k=>after.M.vertices.get(k).p);
 assert.equal(V.length,4);
 const nearest=corners.map(v=>V.map((w,j)=>[j,G.dist(v,w)]).sort((a,b)=>a[1]-b[1])[0]);
 const cornerError=Math.max(...nearest.map(x=>x[1]));
 assert(cornerError<T&&new Set(nearest.map(x=>x[0])).size===4);
 const caps=numbered.filter(e=>after.E.get(e).curve.type!=='line').map(i=>after.E.get(i));
 assert(caps.length===2&&caps.every(e=>e.curve.type==='circle'));
 const bisector=unit(add(...a0.normals));
 const predictedSpan=Math.acos(dot(...a0.normals));
 let arcError=0,midError=0,oppositeMidGap=Infinity;
 const which=new Set();
 for(const e of caps){
  const r=edgePath(e,after.M.vertices),m=G.curvePoint(r.c,(r.t0+r.t1)/2),t=dot(m,a0.u);
  const rank=a0.old.map((v,j)=>[j,Math.abs(v-t)]).sort((a,b)=>a[1]-b[1])[0];
  assert(rank[1]<T);which.add(rank[0]);
  const axis=add(a0.centre,mul(a0.u,a0.old[rank[0]]-dot(a0.centre,a0.u)));
  const expected=add(axis,mul(bisector,A.radius)),wrong=add(axis,mul(bisector,-A.radius));
  arcError=Math.max(arcError,Math.abs(Math.abs(r.t1-r.t0)-predictedSpan));
  midError=Math.max(midError,G.dist(m,expected));
  oppositeMidGap=Math.min(oppositeMidGap,G.dist(m,wrong));
 }
 assert(which.size===2&&arcError<1e-12&&midError<T&&oppositeMidGap>.0039);
 const axial=numbered.flatMap(e=>after.E.get(e).v??[]).map(k=>dot(after.M.vertices.get(k).p,a0.u));
 const end=Math.max(Math.abs(Math.min(...axial)-a0.old[0]),Math.abs(Math.max(...axial)-a0.old[1]));
 assert(a0.axisError<T&&a0.otherOffsetError>1e-5&&end<T);
 assert(badAxis.axisError>1e-4||Math.abs(badAxis.old[0]-a0.old[0])>1e-4);
 results.push({slot:row.key,face:i,earlierEdge:J.i,walls:J.walls,withoutCap:two.map(x=>x.i),swappedCap:bad.i,
   axisError:a0.axisError,otherOffsetError:a0.otherOffsetError,endError:end,cornerError,arcError,midError,oppositeMidGap,wrongCapAxisError:badAxis.axisError,
   wrongCapStartError:Math.abs(badAxis.old[0]-a0.old[0]),radius:A.radius,offsetSigns:a0.sign});
}
assert.equal(new Set(results.map(x=>x.earlierEdge)).size,15);
assert.equal(after.F.size-before.F.size,15);
assert.equal(later.F.size-after.F.size,1);
console.log(JSON.stringify({file:A.file,sourceState:7644,filletState:7998,next:8359,bodyAtom:A.bodyAtom,
       selected:results,fields:A.fields}));
