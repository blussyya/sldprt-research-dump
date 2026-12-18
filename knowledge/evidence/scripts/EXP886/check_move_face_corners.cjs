'use strict';

const fs=require('node:fs'),p=require('node:path'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const tests=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_move_face_placements.py'),root,maps],
                                   {env:{...process.env,NATIVE:'1'}}));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const {dot,sub,add,mul,dist,cross}=G,T=1e-9;
const results=[];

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

function planeIntersection(A,T){
 const n=A.map(f=>f.surface.n);
 const [a,b,c]=[cross(n[1],n[2]),cross(n[2],n[0]),cross(n[0],n[1])];
 const d=dot(n[0],a);
 assert(Math.abs(d)>1e-8);
 return mul(add(add(mul(a,T[0]),mul(b,T[1])),mul(c,T[2])),1/d);
}

function part(M,b){
 const faces=M.faces.filter(f=>f.body===b);
 const ids=f=>new Set(f.loops.flatMap(l=>l.coedges.flatMap(c=>M.edges.get(c.edge).v??[])));
 const vertices=new Set(faces.flatMap(f=>[...ids(f)]));
 return {faces,vertices,ids};
}

function measure(q,earlier,later,body,attr){
 const oldAttr=earlier.owners.get(body),r=q.native,d=q.d1,U=r.M.map(row=>row[0]),k=r.t[0];
 const Q=part(earlier.M,body),S=part(later.M,body),M=new Map(S.faces.map(f=>[f.id,f]));
 const world=f=>dot(U,f.surface.p)+k;
 const plane=Q.faces.filter(f=>f.surface.type==='plane'&&
                     Math.abs(Math.abs(dot(U,f.surface.n))-1)<1e-12&&Math.abs(world(f))<T);
 const [selected]=plane;
 assert.equal(plane.length,1);
 const n=M.get(selected.id);
 assert(n.surface.type==='plane'&&dist(n.surface.n,selected.surface.n)<1e-12);
 const error=Math.abs(world(n)-d);
 assert(error<T);
 assert(Math.abs(world(n)+d)>T);
 assert(dist(r.M[0],U)>.01);
 const corners=Q.ids(selected),changed=[];
 assert.deepEqual(S.ids(n),corners);
 assert.deepEqual(Q.vertices,S.vertices);
 let fixed=0;
 for(const i of Q.vertices){
  const a=earlier.M.vertices.get(i).p,b=later.M.vertices.get(i).p;
  if(!corners.has(i)){assert(dist(a,b)<T);fixed++;continue;}
  assert(dist(a,b)>T);
  const pair=Q.faces.filter(f=>f.surface.type==='plane'&&f.id!==selected.id&&Q.ids(f).has(i));
  assert.equal(pair.length,2);
  for(const f of pair){
   const nv=M.get(f.id);
   assert(nv?.surface.type==='plane'&&dist(nv.surface.n,f.surface.n)<1e-12);
   assert(Math.abs(dot(sub(nv.surface.p,f.surface.p),f.surface.n))<T);
  }
  const three=[selected,...pair],sign=dot(U,selected.surface.n);
  const targets=three.map((f,j)=>dot(f.surface.n,f.surface.p)+(j===0?sign*d:0));
  const expected=planeIntersection(three,targets);
  const shifted=planeIntersection(three,[targets[0]+sign*1e-6,...targets.slice(1)]);
  const e=dist(expected,b),control=dist(shifted,b),pure=dist(add(a,mul(U,d)),b);
  assert(e<T&&control>T);
  changed.push({vertex:i,otherFaces:pair.map(f=>f.id),cornerError:e,offsetControlError:control,pureTranslationError:pure});
 }
 const linear=n.loops.every(L=>L.coedges.every(c=>later.M.edges.get(c.edge).curve.type==='line'));
 assert(linear);
 const {native,...archive}=q;
 return {...archive,body,earlier:{state:earlier.id,atom:oldAttr.ATOM_ID_2001,owner:oldAttr.LAST_BODY_MODIFYING_FEATURE_ID},
         later:{state:later.id,atom:attr.ATOM_ID_2001,owner:attr.LAST_BODY_MODIFYING_FEATURE_ID},
         plane:selected.id,sourcePlaneError:Math.abs(world(selected)),displacementError:error,unchangedVertices:fixed,
         linear,moved:changed};
}

for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name));
 if(createHash('sha256').update(raw).digest('hex')!==tests[0].file)continue;
 const S=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out,M=new Map();
 const bytes=Buffer.from(S[0].body),parsed=XT.parse(bytes,true);
 M.set('final',state(parsed,'final',null));
 const d=delta(Buffer.from(S[1].body),{bytes,parsed},XT,(g,v)=>M.set(g.id,state({...parsed,nodes:[...v.values()]},g.id,g)));
 assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
 for(const l of M.values()){
  const earlier=M.get(l.g?.to??d.first);
  if(!earlier)continue;
  for(const [body,attr] of l.owners){
   const t=tests.find(x=>x.owner===attr.LAST_BODY_MODIFYING_FEATURE_ID);
   if(!t||!earlier.owners.has(body)||earlier.owners.get(body).LAST_BODY_MODIFYING_FEATURE_ID===t.owner)continue;
   results.push(measure(t,earlier,l,body,attr));
  }
 }
 break;
}
assert.equal(results.length,7);
assert.equal(results.reduce((s,r)=>s+r.moved.length,0),30);
assert.equal(results.reduce((s,r)=>s+r.unchangedVertices,0),42);
console.log(JSON.stringify(results.sort((a,b)=>a.owner-b.owner),null,2));
