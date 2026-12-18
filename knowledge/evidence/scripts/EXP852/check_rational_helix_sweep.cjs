'use strict';

// EXP-852. Rebuild the coupling's full rational sweep from its archived pitch and native starting profile.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [file,maps,reader,archive]=process.argv.slice(2).map(s=>p.resolve(s));
const Q=JSON.parse(fs.readFileSync(archive,'utf8'));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const {topology}=require(p.join(reader,'src/parasolid/topology')),{delta}=require('../EXP659/delta_with_forks.cjs');
const raw=fs.readFileSync(file),hash=createHash('sha256').update(raw).digest('hex'),S=P.streams(raw);
assert.equal(hash,Q.file);
const meta=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,hash+'.json.gz'))));
const k=meta.streams[Q.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
const r=P.sections(S[k],0),{dot,sub,cross,add,mul,norm,dist,unit}=G;
let M;
for(const [j,s] of r.out.entries()){
 if(s.kind!=='partition'||r.out[j+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
 assert(!parsed.error);
 const q=delta(Buffer.from(r.out[j+1].body),{bytes,parsed},XT,(g,live)=>{
  if(g.id!==6126)return;
  const X={...parsed,nodes:[...live.values()]};
  assert.deepEqual(topology(X).errors,[]);
  M=build(X);
 });
 assert(!q.error&&!Object.keys(q.mismatch??{}).length,JSON.stringify(q.error??q.mismatch));
}
assert(M);
const f=M.faces.find(f=>f.id===73);
const {p:R,a:A,x:U}=f.surface,V=cross(A,U),step=Math.PI/8,W=Math.cos(step);
const old=Q.helices.find(q=>q.owner===382),wrong=Q.helices.find(q=>q.owner===910);
const revolutions=Math.round(old.turns);
assert(Math.abs(old.turns-revolutions)<1e-12&&revolutions===16);
const sections=revolutions*8,n=sections*2+1;
const knot=[0,0,0];
for(let j=1;j<sections;j++)knot.push(j/sections,j/sections);
knot.push(1,1,1);
const weights=Array.from({length:n},(_,i)=>i%2?W:1);
const exact=(a,b)=>a.length===b.length&&a.every((v,i)=>Object.is(v,b[i]));
const f32=(a,b)=>a.every((v,i)=>Object.is(Math.fround(v),Math.fround(b[i])));
const native=new Map(),expected=new Map(),curves=[],surfaces=[],planeTrim=[];

function make(first,pitch,uniform=false){
 const seed=sub(first,R),h=dot(seed,A),theta=Math.atan2(dot(seed,V),dot(seed,U));
 const radius=norm(sub(seed,mul(A,h)));
 const w=uniform?Array(n).fill(1):weights;
 const ctrl=w.map((weight,i)=>{
  const t=theta+i*step,z=h+i*pitch/16,r=radius/weight;
  return add(add(R,mul(A,z)),add(mul(U,r*Math.cos(t)),mul(V,r*Math.sin(t))));
 });
 return {type:'bspline',degree:2,ctrl,knots:knot,weights:w};
}

for(const [id,e] of M.edges){
 if(e.curve.type!=='bspline')continue;
 const c=e.curve,v=e.v.map(i=>M.vertices.get(i).p);
 assert(c.degree===2&&c.ctrl.length===n);
 assert(exact(c.knots,knot)&&exact(c.weights,weights));
 assert(exact(c.ctrl[0],v[0])&&exact(c.ctrl.at(-1),v[1]));
 const A0=make(v[0],old.pitch),wrongPitch=make(v[0],wrong.pitch),plain=make(v[0],old.pitch,true);
 const max=Math.max(...c.ctrl.map((q,i)=>dist(q,A0.ctrl[i])));
 const bits=c.ctrl.filter((q,i)=>exact(q,A0.ctrl[i])).length;
 const single=c.ctrl.filter((q,i)=>f32(q,A0.ctrl[i])).length;
 assert(max<4e-17&&single===n);
 const samples=12801;
 function curveDifference(C){
  return Math.max(...Array.from({length:samples},(_,j)=>dist(G.curvePoint(c,j/(samples-1)),G.curvePoint(C,j/(samples-1)))));
 }
 const gap=curveDifference(A0),badPitch=curveDifference(wrongPitch),unweighted=curveDifference(plain);
 assert(gap<4e-17&&badPitch>.11&&unweighted>1e-5);
 curves.push({edge:id,knots:knot.length,controls:n,bitExact:bits,float32Exact:single,max,maxSampleError:gap,
              wrongPitchError:badPitch,unweightedSectionError:unweighted});
 native.set(id,c);expected.set(id,A0);
}
assert.equal(curves.length,4);
const F=M.faces.filter(f=>f.body===5547),side=F.filter(f=>f.surface.type==='bspline'),caps=F.filter(f=>f.surface.type==='plane');
assert.equal(F.length,6);assert.equal(side.length,4);assert.equal(caps.length,2);
for(const f of side){
 const g=f.surface,edge=f.loops.flatMap(l=>l.coedges.map(c=>c.edge)),S=edge.filter(e=>native.has(e));
 assert.equal(edge.length,4);assert.equal(S.length,2);
 assert.deepEqual([g.du,g.dv],[1,2]);
 assert(exact(g.ku,[0,0,1,1])&&exact(g.kv,knot));
 const rail=g.ctrl.map(row=>{
  const refs=S.filter(id=>row.length===n&&row.every((v,i)=>exact(v,native.get(id).ctrl[i])));
  assert.equal(refs.length,1);
  return refs[0];
 });
 assert.notEqual(rail[0],rail[1]);
 for(const row of g.weights)assert(exact(row,weights));
 const H={...g,ctrl:rail.map(id=>expected.get(id).ctrl)};
 const errors=[];
 for(let u=0;u<=8;u++)for(let v=0;v<=128;v++){
  errors.push(dist(G.bsplineSurface(g,u/8,v/128).p,G.bsplineSurface(H,u/8,v/128).p));
 }
 assert(Math.max(...errors)<5e-17);
 surfaces.push({face:f.id,rails:rail,controls:2*n,exactStoredRailCopies:2*n,
    samples:errors.length,maxSampleError:Math.max(...errors)});
}
const U0=side.map(f=>surfaces.find(r=>r.face===f.id).rails);
const axisCount=new Map();
for(const e of U0.flat())axisCount.set(e,(axisCount.get(e)??0)+1);
assert.equal(axisCount.size,4);assert([...axisCount.values()].every(n=>n===2));
for(const f of caps){
 const edges=f.loops.flatMap(l=>l.coedges.map(c=>M.edges.get(c.edge)));
 assert.equal(edges.length,4);assert(edges.every(e=>e.curve.type==='line'));
 const ids=new Set(edges.flatMap(e=>e.v));
 assert.equal(ids.size,4);
 const found=[];
 for(const [id,C] of expected){
  const e=M.edges.get(id),j=e.v.findIndex(v=>ids.has(v));
  if(j<0)continue;
  const predicted=j?C.ctrl.at(-1):C.ctrl[0],q=M.vertices.get(e.v[j]).p;
  found.push([id,j,dist(predicted,q),Math.abs(dot(sub(predicted,f.surface.p),f.surface.n))]);
 }
 assert.equal(found.length,4);
 assert(found.every(x=>x[1]===found[0][1]&&x[2]<4e-17&&x[3]<4e-17));
 planeTrim.push({face:f.id,capEnd:found[0][1],vertices:found});
}
assert.notEqual(planeTrim[0].capEnd,planeTrim[1].capEnd);
assert.equal(new Set(F.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge)))).size,12);
console.log(JSON.stringify({file:hash,state:6126,body:5547,totalFaces:F.length,totalEdges:12,sections,curves,surfaces,planeTrim}));
