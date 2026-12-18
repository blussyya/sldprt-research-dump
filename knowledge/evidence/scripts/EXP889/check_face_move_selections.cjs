'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const tests=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_face_move_selections.py'),root,maps],
                                   {env:{...process.env,NATIVE:'1'}}));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const {dot,sub,add,mul,dist,norm}=G,T=1e-9;
const output=[];
const want=new Set([42595,42599,42695,42793]);
const normal=f=>mul(f.surface.n,f.sameSense?1:-1);

function state(X,id,g){
 assert(!X.error&&topology(X).errors.length===0);
 const N=new Map(X.nodes.map(n=>[n.index,n])),M=build(X),owners=new Map();
 for(const n of X.nodes.filter(n=>n.type===81)){
  const name=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(name))continue;
  const A=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(A.length!==1)continue;
  if(!owners.has(n.values.owner))owners.set(n.values.owner,{});
  owners.get(n.values.owner)[name]=A[0];
 }
 return {id,g,M,owners};
}

function part(M,b){
 const F=M.faces.filter(f=>f.body===b),planes=F.filter(f=>f.surface.type==='plane');
 const ids=l=>new Set(l.coedges.flatMap(c=>M.edges.get(c.edge).v??[]));
 const index=new Map(F.map(f=>[f.id,f])), allEdges=new Map();
 for(const f of F)for(const l of f.loops)for(const c of l.coedges){
  if(!allEdges.has(c.edge))allEdges.set(c.edge,new Set());
  allEdges.get(c.edge).add(f.id);
 }
 const vertices=new Set(F.flatMap(f=>f.loops.flatMap(l=>[...ids(l)])));
 return {F,planes,index,ids,allEdges,M,vertices};
}

function settings(q,a,b){
 const m=q.native,d=q.distance,n=m.M.map(v=>v[0]),t=m.t[0];
 const seen=a.planes.filter(F=>Math.abs(Math.abs(dot(F.surface.n,n))-1)<1e-12&&
           Math.abs(dot(F.surface.p,n)+t)<=T);
 assert.equal(seen.length,1);
 const [primary]=seen;
 const direction=Math.sign(dot(n,normal(primary)));
 assert(Math.abs(Math.abs(dot(n,normal(primary)))-1)<1e-12);
 const f=b.index.get(primary.id);
 const sourceError=Math.abs(dot(primary.surface.p,n)+t);
 const planeError=Math.abs(dot(f.surface.p,n)+t-d);
 assert(sourceError<T&&planeError<T);
 assert(Math.abs(dot(f.surface.p,n)+t+d)>T);
 const compare=k=>dist(a.M.vertices.get(k).p,b.M.vertices.get(k).p);
 const retired=[...a.vertices].filter(k=>!b.vertices.has(k));
 const created=[...b.vertices].filter(k=>!a.vertices.has(k));
 assert.equal(retired.length,created.length);
 const moved=[...a.vertices].filter(k=>b.vertices.has(k)&&compare(k)>T);
 return {n,d,direction,primary,sourceError,planeError,moved,fixed:a.vertices.size-moved.length-retired.length,
         retired,created};
}

function replacements(a,b,s){
 const incident=(part,id)=>{
  const edges=[...part.allEdges.keys()].filter(k=>part.M.edges.get(k).v?.includes(id)).sort((x,y)=>x-y);
  assert(edges.length>=2);
  return edges;
 };
 const F=new Map(s.created.map(id=>[id,incident(b,id)])),seen=new Set();
 const rows=s.retired.map(id=>{
  const want=incident(a,id),match=[...F].filter(([,edges])=>want.join(',')===edges.join(','));
  assert.equal(match.length,1);
  const [[replacement]]=match;
  assert(!seen.has(replacement));seen.add(replacement);
  const old=a.M.vertices.get(id).p,now=b.M.vertices.get(replacement).p;
  assert.deepEqual(now,old);
  return {retired:id,replacement,persistentEdges:want,positionError:dist(old,now)};
 });
 assert.equal(seen.size,s.created.length);
 return rows;
}

function one(q,a,b,s){
 const {n,d,moved,primary}=s;
 const vertices=new Set(primary.loops.flatMap(l=>[...a.ids(l)]));
 assert.equal(vertices.size,4);
 assert.deepEqual(new Set(moved),vertices);
 return {planes:[primary.id],vertices:[...vertices].map(id=>{
  const before=a.M.vertices.get(id).p,after=b.M.vertices.get(id).p;
  const e=dist(add(before,mul(n,d)),after);
  const control=dist(add(before,mul(n,d+1e-6)),after);
  assert(e<T&&control>T);
  return {id,error:e,plus1um:control};
 })};
}

function many(q,a,b,s){
 const {n,d,direction,moved,primary}=s;
 const step=direction*d;
 const caps=[];
 for(const f of a.planes){
  if(Math.abs(dot(f.surface.n,n))>1e-12)continue;
  for(const l of f.loops){
   if(l.coedges.length!==q.count)continue;
   const walls=l.coedges.map(c=>[...a.allEdges.get(c.edge)].filter(j=>j!==f.id));
   if(walls.some(k=>k.length!==1))continue;
   const sides=walls.flat();if(!sides.includes(primary.id)||new Set(sides).size!==q.count)continue;
   const P=sides.filter(id=>a.index.get(id).surface.type==='plane');
   const C=sides.filter(id=>a.index.get(id).surface.type==='cylinder');
   if(P.length===4&&C.length===4)caps.push({f,l,sides,P,C});
  }
 }
 assert.equal(caps.length,2);
 const single=new Set(caps[0].sides);
 assert.deepEqual(single,new Set(caps[1].sides));
 const planes=caps[0].P.map(id=>{
  const old=a.index.get(id),now=b.index.get(id),N=normal(old);
  assert(dist(N,normal(now))<1e-12);
  const z=dot(sub(now.surface.p,old.surface.p),N);
  assert(Math.abs(z-step)<T);
  assert(Math.abs(z-step+1e-6)>T);
  return {id,shift:z,error:Math.abs(z-step)};
 });
 const cylinders=caps[0].C.map(id=>{
  const oldFace=a.index.get(id),newFace=b.index.get(id),old=oldFace.surface,now=newFace.surface;
  const radialStep=step*(oldFace.sameSense?1:-1);
  const dc=sub(now.p,old.p),dp=Math.abs(old.r+radialStep-now.r);
  const axis=norm(sub(dc,mul(old.a,dot(dc,old.a))));
  assert(axis<T&&dp<T&&Math.abs(Math.abs(dot(old.a,now.a))-1)<1e-12);
  assert(Math.abs(old.r+radialStep+1e-6-now.r)>T);
  return {id,earlierRadius:old.r,laterRadius:now.r,axisError:axis,radiusError:dp};
 });
 const checked=new Set(),vertices=[];
 for(const {f,l,P,C,sides} of caps){
  const ids=a.ids(l);
  assert.equal(ids.size,8);
  const h=b.index.get(f.id);
  assert(Math.abs(dot(sub(h.surface.p,f.surface.p),f.surface.n))<T);
  for(const id of ids){
   const includes=(face,id)=>face.loops.some(L=>a.ids(L).has(id));
   const fp=P.filter(i=>includes(a.index.get(i),id)),fc=C.filter(i=>includes(a.index.get(i),id));
   assert.equal(fp.length+fc.length,2);assert.equal(fp.length,1);
   const A=a.M.vertices.get(id).p,B=b.M.vertices.get(id).p;
   const T0=add(A,mul(normal(a.index.get(fp[0])),step));
   const err=dist(T0,B),control=dist(add(T0,mul(normal(a.index.get(fp[0])),direction*1e-6)),B);
   assert(!checked.has(id)&&err<T&&control>T);
   const s=b.index.get(fc[0]).surface,dr=sub(T0,s.p);
   assert(Math.abs(norm(sub(dr,mul(s.a,dot(dr,s.a))))-s.r)<T);
   checked.add(id);
   vertices.push({id,cap:f.id,plane:fp[0],cylinder:fc[0],error:err,plus1um:control});
  }
 }
 assert.equal(checked.size,16);
 assert(moved.every(id=>b.vertices.has(id)));
 return {signedOutwardStep:step,planes,cylinders,caps:caps.map(c=>[c.f.id,c.sides]),vertices,otherChangedVertices:moved.filter(id=>!checked.has(id)).length};
}

for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name));
 if(createHash('sha256').update(raw).digest('hex')!==tests[0].file)continue;
 const S=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out;
 for(const [j,q] of S.entries()){
  if(q.kind!=='partition'||S[j+1]?.kind!=='deltas')continue;
  const bytes=Buffer.from(q.body),parsed=XT.parse(bytes,true),have=new Map();
  const x=delta(Buffer.from(S[j+1].body),{bytes,parsed},XT,(g,L)=>{
   if(want.has(g.id))have.set(g.id,state({...parsed,nodes:[...L.values()]},g.id,g));
  });
  assert(!x.error&&!Object.keys(x.mismatch??{}).length,x.error);
  for(const later of have.values()){
   const earlier=have.get(later.g.to);if(!earlier)continue;
   for(const [body,attr] of later.owners){
    const q=tests.find(q=>q.owner===attr.LAST_BODY_MODIFYING_FEATURE_ID);if(!q)continue;
    const old=earlier.owners.get(body);
    assert(old?.LAST_BODY_MODIFYING_FEATURE_ID===q.sourceOwner&&old.ATOM_ID_2001===q.sourceAtom);
    const a=part(earlier.M,body),b=part(later.M,body),s=settings(q,a,b);
    const measure=q.count===1?one(q,a,b,s):many(q,a,b,s);

    const sameGeometry=replacements(a,b,s);
    const {native,...archive}=q;
    output.push({...archive,body,section:j,prior:earlier.id,later:later.id,
                 atom:attr.ATOM_ID_2001,primary:s.primary.id,sourceError:s.sourceError,
                 planeError:s.planeError,moved:s.moved.length,fixed:s.fixed,retiredVertices:s.retired,createdVertices:s.created,stationaryReplacements:sameGeometry,...measure});
   }
  }
 }
 break;
}
assert.equal(output.length,2);
console.log(JSON.stringify(output.sort((a,b)=>a.count-b.count),null,2));
