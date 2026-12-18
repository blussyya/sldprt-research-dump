'use strict';

// EXP-865. Compare only retained chamfer face keys and their two archive-selected supports.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_chamfer_subset.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{edgePath}=require(p.join(reader,'src/brep/volume'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;
const dir=p.join(root,'test files online');
const file=fs.readdirSync(dir,{recursive:true}).find(x=>p.basename(x).startsWith(A.file.slice(0,8)));
const raw=fs.readFileSync(p.join(dir,file));assert.equal(createHash('sha256').update(raw).digest('hex'),A.file);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const b=P.streams(raw)[ix.streams[A.stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
const sections=P.sections(b,0).out,states=new Map(),roles={2898:88,3209:91};
const edges=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
function collect(x,id,to){
 if(!roles[id])return;
 assert.deepEqual(topology(x).errors,[]);
 const N=new Map(x.nodes.map(x=>[x.index,x])),names=new Map(),atom=new Map(),owner=new Map();
 for(const q of x.nodes.filter(n=>n.type===81)){
  const t=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  const v=N.get(q.values.owner),rows=q.values.fields.flatMap(j=>N.get(j)?.type===82?[Array.from(N.get(j).values.values)]:[]);
  if(t==='FACE_ID_2001'&&v?.type===14&&rows[0]?.length>=5){
   const k=v.values.node_id;
   if(!names.has(k))names.set(k,[]);
   names.get(k).push(rows[0]);
  }else if(v?.type===12&&rows[0]?.length===1){
   if(t==='ATOM_ID_2001')atom.set(v.index,rows[0][0]);
   if(t==='LAST_BODY_MODIFYING_FEATURE_ID')owner.set(v.index,rows[0][0]);
  }
 }
 const B=[...owner].filter(([k,v])=>v===roles[id]&&atom.get(k)===A.atom);
 assert.deepEqual(B,[[2,roles[id]]]);
 const M=build(x),F=new Map(M.faces.filter(f=>f.body===2).map(f=>[f.id,f]));
 states.set(id,{M,F,names,to});
}
for(const [j,q] of sections.entries()){
 if(q.kind!=='partition'||sections[j+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(q.body),parsed=X.parse(bytes,true);
 assert(!parsed.error);
 const d=delta(Buffer.from(sections[j+1].body),{bytes,parsed},X,(g,live)=>collect({...parsed,nodes:[...live.values()]},g.id,g.to));
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
}
const O=states.get(2898),N=states.get(3209);
assert.equal(N.to,2898);
const gets=(S,f,s,k,t)=>[...S.F.keys()].filter(i=>S.names.get(i)?.some(x=>x[0]===t&&x[1]===f&&x[2]===s&&x[4]===k));
const active=A.wrappers.flatMap(row=>gets(N,A.owner,A.stamp,row.slot,72).map(i=>({key:row.slot,i,row})));
assert.deepEqual(active.map(q=>q.key),[5,6]);
assert.deepEqual(active.map(q=>q.i),[1036,1034]);
assert(A.wrappers.every(row=>!gets(O,A.owner,A.stamp,row.slot,72).length&&
                              !gets(N,A.owner,A.stamp+1,row.slot,72).length));
assert.equal(N.F.size-O.F.size,2);
const uses=[...A.words].reverse().map(([a,word],i)=>[active[i].key,a,word]);
const source=[];
for(const {key,i,row} of active){
 const tagged=row.names.slice(0,2).map(([,tag,o,s,k])=>gets(O,o,s,k,tag===0x824f?81:83));
 assert(tagged.every(t=>t.length===1));
 const [cap,support]=tagged.map(([v])=>O.F.get(v));
 assert.equal(cap.id,325);
 const SH=[...edges(support)].filter(v=>edges(cap).has(v));
 assert.equal(SH.length,1);
 assert(N.F.has(support.id));
 const f=N.F.get(i),J=edges(f);
 assert([...edges(N.F.get(support.id))].some(e=>J.has(e))&&[...edges(N.F.get(cap.id))].some(e=>J.has(e)));
 source.push({key,i,cap,support,edge:O.M.edges.get(SH[0])});
}
assert.deepEqual(source.map(u=>u.edge.id),[307,308]);
const [a,c]=source,L=a.support.surface,Y=c.support.surface,Z=a.cap.surface;
assert.deepEqual([L.type,Y.type,Z.type],['plane','cylinder','plane']);
assert([L.n,Y.a,Z.n].every((v,j)=>G.dist(v,[[-1,0,0],[0,0,-1],[0,0,1]][j])<1e-12));
const d=A.distance,z0=Z.p[2],z1=z0-d*Math.tan(A.angle),x1=L.p[0],x0=x1-d,r1=Y.r,r0=r1-d;
const pa=N.F.get(a.i),pc=N.F.get(c.i);
assert.deepEqual([pa.surface.type,pc.surface.type],['plane','cone']);
const normal=[Math.sin(A.angle),0,Math.cos(A.angle)],planeError=G.dist(pa.surface.n,normal);
assert(planeError<1e-12&&G.dist(pa.surface.p,[x0,0,z0])<T);
assert(G.dist(pc.surface.p,[0,0,z0])<T&&Math.abs(pc.surface.r-r0)<T&&
       Math.abs(pc.surface.angle-A.angle)<1e-12&&G.dist(pc.surface.a,Y.a)<1e-12);
const corners=[[x0,r0,z0],[x1,r1,z1]].flatMap(([x,r,z])=>[-1,1].map(s=>[x,s*Math.sqrt(r*r-x*x),z]));
const trimEdges=[...new Set([...edges(pa),...edges(pc)])].map(i=>N.M.edges.get(i));
const pts=[...new Set(trimEdges.flatMap(e=>e.v??[]))].map(i=>N.M.vertices.get(i).p);
assert.equal(pts.length,4);
const matches=corners.map(v=>pts.map((w,j)=>[j,G.dist(v,w)]).filter(q=>q[1]<T));
assert(matches.every(q=>q.length===1)&&new Set(matches.map(q=>q[0][0])).size===4);
const cornerError=Math.max(...matches.map(q=>q[0][1]));
let chartError=0,chartRows=0,spanError=0,wrongArc=0;
assert.deepEqual(trimEdges.map(e=>e.curve.type).sort(),['circle','circle','intersection','intersection','line','line']);
for(const e of trimEdges){
 const c0=e.curve;
 if(c0.type==='intersection'){
  assert.deepEqual(c0.surfaces.map(s=>s.node).sort((a,b)=>a-b),[pa.surface.node,pc.surface.node].sort((a,b)=>a-b));
  assert(c0.chart.length>=2);
  for(const q of c0.chart){
   const t=(q[2]-z0)/(z1-z0),x=x0+(x1-x0)*t,r=r0+(r1-r0)*t;
   chartError=Math.max(chartError,Math.abs(q[0]-x),Math.abs(Math.hypot(q[0],q[1])-r));
   chartRows++;
  }
 }else if(c0.type==='circle'){
  const v=edgePath(e,N.M.vertices);
  const rr=c0.c[2]>(z0+z1)/2?[x0,r0]:[x1,r1];
  const angle=2*Math.acos(rr[0]/rr[1]);
  const actual=Math.abs(v.t1-v.t0);
  spanError=Math.max(spanError,Math.abs(actual-(2*Math.PI-angle)));
  wrongArc=Math.max(wrongArc,Math.abs(actual-angle));
 }
}
assert(chartError<T&&chartRows>=4&&spanError<1e-12&&wrongArc>.5,JSON.stringify({chartError,chartRows,spanError,wrongArc}));
console.log(JSON.stringify({file:A.file,earlier:2898,later:3209,bodyAtom:A.atom,
 source:source.map(q=>({slot:q.key,face:q.i,source:q.edge.id,support:[q.cap.id,q.support.id]})),
 uses,cornerError,planeError,chartRows,chartError,spanError,wrongArc,fields:A.fields}));
