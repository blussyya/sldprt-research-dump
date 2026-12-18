'use strict';

// EXP-851. Verify the saved coupling helix against the first swept native body.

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
const {dot,sub,cross,mul,norm}=G,TAU=2*Math.PI;
function collect(X,id){
 assert.deepEqual(topology(X).errors,[]);
 const M=build(X),N=new Map(X.nodes.map(q=>[q.index,q])),faces=new Set();
 const hidden=new Set(X.hidden??[]),ID=new Map(),used=new Set();
 let next=X.nodes.reduce((m,n)=>Math.max(m,n.values?.node_id??0),0)+1;
 const owner=n=>N.get(n.values.shell)?.values?.body??N.get(n.values.front_shell)?.values?.body;
 const order=X.nodes.filter(q=>q.type===14).sort((a,b)=>hidden.has(owner(a))-hidden.has(owner(b))||a.index-b.index);
 for(const n of order){
  ID.set(n.index,used.has(n.values.node_id)?next++:n.values.node_id);
  used.add(n.values.node_id);
 }
 for(const a of X.nodes.filter(q=>q.type===81&&N.get(q.values.owner)?.type===14)){
  const tag=N.get(N.get(a.values.definition)?.values?.identifier)?.values?.string;
  if(tag!=='FACE_ID_2001')continue;
  const row=N.get(a.values.fields[2])?.values?.values;
  if(row?.[1]===406)faces.add(ID.get(a.values.owner));
 }
 states[id]={M,faces};
}
for(const [j,s] of r.out.entries()){
 if(s.kind!=='partition'||r.out[j+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true);
 assert(!parsed.error);
 const res=delta(Buffer.from(r.out[j+1].body),{bytes,parsed},XT,(g,live)=>{
  if([6126,6139].includes(g.id))collect({...parsed,nodes:[...live.values()]},g.id);
 });
 assert(!res.error&&!Object.keys(res.mismatch??{}).length,JSON.stringify(res.error??res.mismatch));
}
const {M,faces}=states[6126],earlier=states[6139];
assert.equal(faces.size,6);assert.equal(earlier.faces.size,0);
const c=M.faces.find(s=>s.id===73),b=c.surface;
assert.equal(b.type,'cylinder');
assert(Math.abs(b.r-Q.sourceArcRadii[0])<1e-17);
assert(G.dist(b.a,[0,1,0])<1e-15);
const R=b.p,U=b.x,W=cross(b.a,U),rows=[];
const {height,pitch,turns,adjacentValue}=Q.helices[0],other=Q.helices[1];
for(const [id,e] of M.edges){
 if(e.curve.type!=='bspline')continue;
 assert(!earlier.M.edges.has(id));
 const attachments=M.faces.filter(f=>f.loops.some(l=>l.coedges.some(x=>x.edge===id)));
 assert(attachments.some(f=>faces.has(f.id)));
 const c=e.curve,[lo,hi]=G.curveRange(c),data=[];
 let cycles=0,prev=null;
 for(let j=0;j<=12800;j++){
  const v=G.curvePoint(c,lo+(hi-lo)*j/12800),d=sub(v,R),Z=dot(d,b.a),T=Math.atan2(dot(d,W),dot(d,U));
  if(prev!==null&&T-prev>Math.PI)cycles--;
  if(prev!==null&&T-prev<-Math.PI)cycles++;
  prev=T;
  data.push([T+cycles*TAU,Z,norm(sub(d,mul(b.a,Z)))]);
 }
 const [sta,end]=[data[0],data.at(-1)],s=(end[0]-sta[0])/TAU,h=end[1]-sta[1];
 const gap=p=>Math.max(...data.map(([t,z])=>Math.abs(z-sta[1]-(t-sta[0])*p/TAU)));
 assert(Math.abs(turns-s)<3e-13&&Math.abs(height-h)<1e-16&&Math.abs(h/s-pitch)<3e-18);
 assert(gap(pitch)<9e-7&&gap(-pitch)>.04&&gap(other.pitch)>.11);
 const min=Math.min(...data.map(t=>t[2])),max=Math.max(...data.map(t=>t[2]));
 assert(max-min<4e-17&&Math.abs(max-adjacentValue)>.0018);
 rows.push({edge:id,faceNames:attachments.filter(f=>faces.has(f.id)).map(f=>f.id),turns:s,span:h,
            pitch:h/s,radialRange:[min,max],archivedPitchResidual:gap(pitch),
            reversedPitchResidual:gap(-pitch),otherFeaturePitchResidual:gap(other.pitch)});
}
assert.equal(rows.length,4);
console.log(JSON.stringify({file:h,state:6126,earlier:6139,axisFace:73,sourceRadius:b.r,
  namedSweepFaces:[...faces].sort((a,b)=>a-b),samplesPerCurve:12801,rows}));
