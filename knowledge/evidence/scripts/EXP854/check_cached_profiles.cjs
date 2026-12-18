'use strict';

// EXP-854. Identify complete cached boundaries and clipped side supports in native history.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [file,maps,reader,archive]=process.argv.slice(2).map(s=>p.resolve(s));
const Q=JSON.parse(fs.readFileSync(archive,'utf8'));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const raw=fs.readFileSync(file),h=createHash('sha256').update(raw).digest('hex'),S=P.streams(raw);
assert.equal(h,Q.file);
const metadata=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
const name=metadata.streams[Q.stream].name,b=Buffer.from(S[name]),K=name.replace(/-ResolvedFeatures$/,'-Partition');
const {sub,dot,cross,unit,mul,norm,dist,add}=G,T=1e-9;
const snapshots=new Map(),models=new Map();
for(const q of Q.packages){
 const s=P.sections(b,q.start).out[0];
 assert.equal(s.kind,'plain');
 assert.equal(s.body.length,q.expanded);
 assert.equal(createHash('sha256').update(s.body).digest('hex'),q.sha);
 const x=X.parse(s.body,true);
 assert(!x.error);
 assert.deepEqual(topology(x).errors,[]);
 const M=build(x);
 assert.equal(M.faces.length,1);
 assert.equal(M.faces[0].surface.type,'plane');
 models.set(q.start,M);
}
function collect(r,id){
 assert.deepEqual(topology(r).errors,[]);
 const M=build(r),N=new Map(r.nodes.map(n=>[n.index,n])),role={};
 for(const n of r.nodes.filter(n=>n.type===81&&n.values.owner===2)){
  const key=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const a=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  assert.equal(a.length,1);
  role[key]=a[0];
 }
 snapshots.set(id,{M,role});
}
const section=P.sections(S[K],0).out;
for(const [j,s] of section.entries()){
 if(s.kind!=='partition')continue;
 const bytes=Buffer.from(s.body),parsed=X.parse(bytes,true);
 assert(!parsed.error);
 if(section[j+1]?.kind!=='deltas')continue;
 const q=delta(Buffer.from(section[j+1].body),{bytes,parsed},X,(g,live)=>{
  if([1284,1285,1322,1353,1424,1435,1496].includes(g.id))collect({...parsed,nodes:[...live.values()]},g.id);
 });
 assert(!q.error&&!Object.keys(q.mismatch??{}).length,JSON.stringify(q.error??q.mismatch));
}
assert.equal(snapshots.size,7);
const idset=f=>f.loops.map(l=>new Set(l.coedges.map(c=>c.edge)));

function boundary(C,M,h,shift=[0,0,0]){
 const f=C.faces[0],axis=f.surface.n,D=add(mul(axis,h),shift),result={};
 for(const [i,e] of C.edges){
  const c=e.curve,out=[];
  for(const [j,v] of M.edges){
   const r=v.curve;
   if(c.type!==r.type)continue;
   if(c.type==='circle'&&(!e.v||!v.v)){
    if(e.v||v.v)continue;
    const res=Math.max(dist(add(c.c,D),r.c),Math.abs(c.r-r.r),Math.abs(Math.abs(dot(c.n,r.n))-1));
    if(res<=T)out.push([j,res]);
    continue;
   }
   if(!e.v||!v.v)continue;
   const a=e.v.map(k=>add(C.vertices.get(k).p,D)),b=v.v.map(k=>M.vertices.get(k).p);
   const diff=([x,y])=>Math.max(dist(a[0],x),dist(a[1],y));
   const err=Math.min(diff(b),diff(b.slice().reverse()));
   if(err>T)continue;
   if(c.type==='line'){out.push([j,err]);continue;}
   assert.equal(c.type,'circle');
   const x=edgePath(e,C.vertices),y=edgePath(v,M.vertices);
   const turn=order=>Math.max(...Array.from({length:9},(_,k)=>{
    const v=k/8,a=x.t0+(x.t1-x.t0)*v,b=order?y.t0+(y.t1-y.t0)*v:y.t1+(y.t0-y.t1)*v;
    return dist(add(G.curvePoint(x.c,a),D),G.curvePoint(y.c,b));
   }));
   const res=Math.min(turn(true),turn(false));
   if(res<=T)out.push([j,res]);
  }
  if(out.length)result[i]=out;
 }
 return result;
}
function whole(start,id,h0,count,kind){
 const C=models.get(start),{M,role}=snapshots.get(id),B=boundary(C,M,h0);
 assert.equal(Object.keys(B).length,count);
 assert.equal(Object.keys(boundary(C,M,h0,mul(C.faces[0].surface.x,1e-6))).length,0);
 const loops=idset(C.faces[0]),expected=loops.map(L=>new Set([...L].flatMap(i=>B[i]?.map(q=>q[0])??[])));
 const matches=[];
 for(const f of M.faces){
  if(f.surface.type!=='plane')continue;
  const found=expected.map(L=>idset(f).some(K=>K.size===L.size&&[...K].every(i=>L.has(i))));
  if(found.every(x=>x))matches.push([f.id,f.loops.length]);
 }
 assert.equal(matches.length,1);
 if(kind==='fullFace')assert.equal(matches[0][1],loops.length);
 const max=Math.max(...Object.values(B).flat().map(v=>v[1]));
 return {start,id,role,normalShift:h0,matchedEdges:count,loops:loops.length,targets:matches,max};
}
function lateral(start,id,expected){
 const C=models.get(start),{M,role}=snapshots.get(id),n=C.faces[0].surface.n,out=[];
 for(const [j,e] of C.edges){
  if(e.curve.type!=='line')continue;
  const [a,b]=e.v.map(k=>C.vertices.get(k).p),u=unit(sub(b,a)),side=cross(u,n);
  for(const f of M.faces){
   const S=f.surface,error=Math.abs(dot(sub(S.p??[0,0,0],a),side));
   if(S.type!=='plane'||Math.abs(Math.abs(dot(S.n,side))-1)>1e-12||error>T)continue;
   const keys=new Set(f.loops.flatMap(l=>l.coedges.flatMap(c=>M.edges.get(c.edge).v??[])));
   if(!keys.size)continue;
   const q=[...keys].map(k=>sub(M.vertices.get(k).p,a));
   const U=q.map(v=>dot(v,u)),N=q.map(v=>dot(v,n));
   out.push({edge:j,face:f.id,error,sourceLength:dist(a,b),along:[Math.min(...U),Math.max(...U)],
     normal:[Math.min(...N),Math.max(...N)]});
  }
 }
 assert.equal(out.length,expected);
 return {start,id,role,walls:out};
}
const complete=[
 whole(55155,1435,0,8,'loop'),
 whole(55155,1435,-.0103,8,'loop'),
 whole(111088,1496,0,4,'loop'),
 whole(111088,1496,.1,4,'loop'),
 whole(137555,1285,0,16,'fullFace')
];
const sides=[lateral(109590,1322,3),lateral(109590,1353,0),
             lateral(135993,1284,2),lateral(135993,1285,0)];
const earlier=boundary(models.get(137555),snapshots.get(1322).M,0);
assert.equal(Object.keys(earlier).length,8);
assert(Object.keys(earlier).every(k=>!models.get(137555).edges.get(Number(k)).v));
const last=boundary(models.get(137555),snapshots.get(1284).M,0);
assert.equal(Object.keys(last).length,15);
const faceSizes=[...models].map(([k,x])=>[k,x.edges.size,x.faces[0].loops.length]);
console.log(JSON.stringify({file:h,complete,sides,preFilletCircleMatches:Object.keys(earlier).map(Number),
  laterCompleteEdgeCount:Object.keys(last).length,faceSizes}));
