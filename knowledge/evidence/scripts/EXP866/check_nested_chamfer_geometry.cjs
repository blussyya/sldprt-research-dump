'use strict';

// EXP-866. Verify a nested collar selector against both circular edges of the named end face.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_nested_chamfer_list.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const dir=p.join(root,'test files online');
const file=fs.readdirSync(dir,{recursive:true}).find(x=>p.basename(x).startsWith(A.file.slice(0,8)));
const raw=fs.readFileSync(p.join(dir,file));assert.equal(createHash('sha256').update(raw).digest('hex'),A.file);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const b=P.streams(raw)[ix.streams[A.stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
const S=P.sections(b,0).out;
const states=new Map(),T=1e-9;
const edges=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
function collect(x,id,last){
 assert.deepEqual(topology(x).errors,[]);
 const N=new Map(x.nodes.map(r=>[r.index,r])),name=new Map(),owners=new Map(),atoms=new Map();
 for(const q of x.nodes.filter(v=>v.type===81)){
  const l=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  const a=N.get(q.values.owner);
  const rows=q.values.fields.flatMap(j=>N.get(j)?.type===82?[Array.from(N.get(j).values.values)]:[]);
  if(l==='FACE_ID_2001'&&a?.type===14&&rows[0]?.length>=5){
   const k=a.values.node_id;
   if(!name.has(k))name.set(k,[]);
   name.get(k).push(rows[0]);
  }else if(a?.type===12&&rows[0]?.length===1){
   if(l==='ATOM_ID_2001')atoms.set(a.index,rows[0][0]);
   if(l==='LAST_BODY_MODIFYING_FEATURE_ID')owners.set(a.index,rows[0][0]);
  }
 }
 const scope=[...owners].filter(([i,v])=>v===last&&atoms.get(i)===A.bodyAtom);
 assert.deepEqual(scope,[[2,last]]);
 const M=build(x),faces=new Map(M.faces.filter(f=>f.body===2).map(f=>[f.id,f]));
 states.set(id,{M,faces,name});
}
for(const [j,s] of S.entries()){
 if(s.kind!=='partition')continue;
 const bytes=Buffer.from(s.body),x=X.parse(bytes,true);
 assert(!x.error);
 if(j===0)collect(x,'final:0',46);
 if(S[j+1]?.kind!=='deltas')continue;
 const q=delta(Buffer.from(S[j+1].body),{bytes,parsed:x},X,(g,live)=>{
  if(g.id===222){
   assert.equal(g.prev,0);
   collect({...x,nodes:[...live.values()]},222,43);
  }
 });
 assert(!q.error&&!Object.keys(q.mismatch??{}).length);
}
const O=states.get(222),N=states.get('final:0');
assert.equal(N.faces.size-O.faces.size,5);
const refs={0x8101:40,0x810a:74,0x8183:83,0x8186:81};
function pick(o,tag,own,s,k){
 const hits=[...o.faces.keys()].filter(i=>o.name.get(i)?.some(x=>x[0]===tag&&x[1]===own&&x[2]===s&&x[4]===k));
 assert.equal(hits.length,1);
 return o.faces.get(hits[0]);
}
const faceFor=q=>pick(O,refs[q[1]],...q.slice(2));
const C=A.nested.map(faceFor),[end,...walls]=C;
assert.equal(end.surface.type,'plane');
assert(walls.every(f=>f.surface.type==='cylinder'));
const used=new Set();
const shape=[];
for(const row of A.wrappers){
 const [p,q]=row.names.slice(0,2).map(faceFor);
 const supports=[p,q].sort((a,b)=>a.surface.type==='plane'?-1:1);
 const [cap,wall]=supports;
 assert.deepEqual(supports.map(f=>f.surface.type),['plane','cylinder']);
 const e=[...edges(cap)].filter(i=>edges(wall).has(i));
 assert.equal(e.length,1);
 const sharp=O.M.edges.get(e[0]);
 assert.equal(sharp.curve.type,'circle');assert(!sharp.v);
 const linked=row.slot<=2;
 if(linked)assert(cap.id===end.id&&walls.some(v=>v.id===wall.id));
 else assert(cap.id!==end.id);
 used.add(sharp.id);
 const f=pick(N,72,A.owner,A.stamp,row.slot);
 assert.equal(f.surface.type,'cone');
 assert(Math.abs(f.surface.angle-A.angle)<1e-12);
 assert(Math.abs(Math.abs(G.dot(f.surface.a,sharp.curve.n))-1)<1e-12);
 const I=edges(f),arcs=[...I].map(k=>N.M.edges.get(k));
 assert(arcs.length===2&&arcs.every(e=>e.curve.type==='circle'&&!e.v));
 const Q=arcs.map(e=>edgePath(e,N.M.vertices));
 assert(Q.every(p=>Math.abs(Math.abs(p.t1-p.t0)-2*Math.PI)<1e-12));
 assert([...edges(N.faces.get(cap.id))].some(k=>I.has(k))&&
        [...edges(N.faces.get(wall.id))].some(k=>I.has(k)));
 const radial=wall.sameSense?-1:1,axis=G.mul(cap.surface.n,cap.sameSense?-1:1);
 function predicted(d){
  return [[sharp.curve.c,sharp.curve.r+radial*d],
          [G.add(sharp.curve.c,G.mul(axis,d*Math.tan(A.angle))),sharp.curve.r]];
 }
 function errors(d){
  const E=predicted(d).map(([center,radius])=>arcs.map(e=>
   Math.max(G.dist(center,e.curve.c),Math.abs(e.curve.r-radius))));
  return Math.min(Math.max(E[0][0],E[1][1]),Math.max(E[0][1],E[1][0]));
 }
 const error=errors(A.distance),negative=errors(A.distance+1e-6);
 assert(error<T&&negative>9e-7);
 shape.push({slot:row.slot,support:[cap.id,wall.id],earlierEdge:sharp.id,nativeCone:f.id,
             selector:linked?'nested-face':'local-word',localWord:linked?null:A.words[5-row.slot][1],
             trimError:error,wrongDistanceError:negative});
}
assert.equal(used.size,5);
assert.deepEqual(shape.map(q=>q.earlierEdge),[112,103,54,5,20]);
const nestedEdges=[...edges(end)].filter(k=>walls.some(w=>edges(w).has(k)));
assert.deepEqual([...nestedEdges].sort((a,b)=>a-b),[103,112]);
console.log(JSON.stringify({file:A.file,predecessor:222,result:'final:0',bodyAtom:A.bodyAtom,
      nestedFace:end.id,nestedEdges,shape,fields:A.fields}));
