'use strict';

// EXP-851. Compare the nominal helix to the first native cut state, without its display mesh.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [file,maps,reader,archive]=process.argv.slice(2).map(s=>p.resolve(s));
const Q=JSON.parse(fs.readFileSync(archive,'utf8'));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const {topology}=require(p.join(reader,'src/parasolid/topology')),{delta}=require('../EXP659/delta_with_forks.cjs');
const raw=fs.readFileSync(file),h=createHash('sha256').update(raw).digest('hex'),A=P.streams(raw);
assert.equal(h,Q.file);
const index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
const k=index.streams[Q.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
const r=P.sections(A[k],0),states={};
const {dot,sub,cross,mul,norm}=G;
const [phase,height,pitch,turns,radius]=Q.archive,TAU=2*Math.PI;
function collect(X,id){
 assert.deepEqual(topology(X).errors,[]);
 const M=build(X),N=new Map(X.nodes.map(q=>[q.index,q])),roles={};
 for(const n of X.nodes.filter(q=>q.type===81)){
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(tag!=='LAST_BODY_MODIFYING_FEATURE_ID'&&tag!=='ATOM_ID_2001')continue;
  const owner=N.get(n.values.owner);
  if(owner?.type!==12||owner.index!==2)continue;
  const row=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  assert.equal(row.length,1);
  roles[tag]=row[0];
 }
 states[id]={M,roles};
}
for(const [j,s] of r.out.entries()){
 if(s.kind!=='partition'||r.out[j+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
 assert(!parsed.error);
 const out=delta(Buffer.from(r.out[j+1].body),{bytes,parsed},XT,(g,live)=>{
  if([7726,7741].includes(g.id))collect({...parsed,nodes:[...live.values()]},g.id);
 });
 assert(!out.error&&!Object.keys(out.mismatch??{}).length,JSON.stringify(out.error??out.mismatch));
}
const {M,roles}=states[7726],earlier=states[7741];
assert.deepEqual(roles,{ATOM_ID_2001:118,LAST_BODY_MODIFYING_FEATURE_ID:Q.cut});
assert.deepEqual(earlier.roles,{ATOM_ID_2001:112,LAST_BODY_MODIFYING_FEATURE_ID:697});

const f=M.faces.filter(f=>f.body===2&&f.surface.type==='cylinder'&&Math.abs(f.surface.r-radius)<5e-18);
assert.equal(f.length,1);
const s=f[0].surface;
assert(G.dist(s.a,[0,0,1])<1e-15);
const X=s.p,U=s.x,V=cross(s.a,U);
function measure(points){
 let previous=null,theta=0;
 const data=points.map(q=>{
  const d=sub(q,X),now=Math.atan2(dot(V,d),dot(U,d)),Z=dot(d,s.a);
  theta=previous===null?now:theta+Math.atan2(Math.sin(now-previous),Math.cos(now-previous));
  previous=now;
  return [theta,Z,norm(sub(d,mul(s.a,Z)))];
 });
 const [a,b]=[data[0],data.at(-1)],n=(b[0]-a[0])/TAU,p=(b[1]-a[1])/n;
 const gap=(step)=>Math.max(...data.map(([t,z])=>Math.abs(z-a[1]-(t-a[0])*step/TAU)));
 return {samples:data.length,signedTurns:n,sampledPitch:p,axialSpan:Math.abs(b[1]-a[1]),
   startAngle:Math.atan2(points[0][1]-X[1],points[0][0]-X[0]),
   axisRadiusRange:[Math.min(...data.map(q=>q[2])),Math.max(...data.map(q=>q[2]))],
   archivedPitchResidual:gap(pitch),reversedPitchResidual:gap(-pitch),radiusAsPitchResidual:gap(radius)};
}
const root=[];
for(const [id,e] of M.edges)if(e.curve.type==='bspline'){
 assert(!earlier.M.edges.has(id));
 const c=e.curve,[lo,hi]=G.curveRange(c),points=Array.from({length:12801},(_,j)=>G.curvePoint(c,lo+(hi-lo)*j/12800));
 const q=measure(points);
 assert.equal(c.degree,3);assert.equal(c.ctrl.length,300);
 assert(Math.abs(q.startAngle-phase)<1e-12);
 assert(Math.abs(q.sampledPitch-pitch)<2e-9);
 assert(Math.abs(q.axialSpan-height)<3e-8);
 assert(Math.abs(q.signedTurns+turns)<2e-7);
 assert(q.archivedPitchResidual<1e-7&&q.reversedPitchResidual>.01&&q.radiusAsPitchResidual>.01);
 root.push({edge:id,degree:c.degree,controls:c.ctrl.length,...q});
}
assert.equal(root.length,2);
const outer=[];
for(const [id,e] of M.edges)if(e.curve.type==='intersection'&&e.curve.surfaces.some(S=>S.node===s.node)
                               &&e.curve.chart.length>200){
 assert(!earlier.M.edges.has(id));
 const q=measure(e.curve.chart);
 assert(Math.max(...q.axisRadiusRange.map(v=>Math.abs(v-radius)))<4e-16);
 assert(Math.abs(q.sampledPitch-pitch)<1.2e-7);
 assert(q.archivedPitchResidual<4e-6);
 outer.push({edge:id,...q});
}
assert.equal(outer.length,2);
console.log(JSON.stringify({file:h,cutState:7726,previousState:7741,roles,earlier:earlier.roles,
  cylinderRadius:s.r,root,outer}));
