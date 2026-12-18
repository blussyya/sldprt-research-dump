'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_mixed_chamfer.py'),root,maps]));
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
let raw;
search: for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 if(!fs.existsSync(dir))continue;
 for(const path of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(path))continue;
  const data=fs.readFileSync(p.join(dir,path));
  if(createHash('sha256').update(data).digest('hex')===A.file){raw=data;break search;}
 }
}
assert(raw);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,A.file+'.json.gz'))));
const native=ix.streams[A.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
const S=P.sections(P.streams(raw)[native],0).out,states=new Map(),T=1e-9;
function index(x,id){
 assert.deepEqual(topology(x).errors,[]);
 const nodes=new Map(x.nodes.map(q=>[q.index,q])), names=new Map(),atoms=new Map(),owners=new Map();
 for(const q of x.nodes.filter(v=>v.type===81)){
  const label=nodes.get(nodes.get(q.values.definition)?.values?.identifier)?.values?.string;
  const v=nodes.get(q.values.owner),f=q.values.fields.flatMap(i=>nodes.get(i)?.type===82?
   [Array.from(nodes.get(i).values.values)]:[]);
  if(label==='FACE_ID_2001'&&v?.type===14){
   const i=v.values.node_id;if(!names.has(i))names.set(i,[]);names.get(i).push(f[0]);
  }else if(label==='ATOM_ID_2001'&&v?.type===12)atoms.set(v.index,f[0][0]);
  else if(label==='LAST_BODY_MODIFYING_FEATURE_ID'&&v?.type===12)owners.set(v.index,f[0][0]);
 }
 const b=[...atoms].filter(x=>x[1]===A.atom);assert.equal(b.length,1);
 const [key]=b[0],M=build(x),F=M.faces.filter(f=>f.body===key);
 states.set(id,{F,M,names,last:owners.get(key)});
}
for(const [i,s] of S.entries()){
 if(s.kind!=='partition'||S[i+1]?.kind!=='deltas')continue;
 const bytes=Buffer.from(s.body),x=X.parse(bytes,true);assert(!x.error);
 const q=delta(Buffer.from(S[i+1].body),{bytes,parsed:x},X,(g,live)=>{
  if(g.id===523)assert.equal(g.to,565);
  if(g.id===523||g.id===565)index({...x,nodes:[...live.values()]},g.id);
 });
 assert(!q.error&&!Object.keys(q.mismatch??{}).length);
}
const before=states.get(565),after=states.get(523);
assert.equal(before.last,113);assert.equal(after.last,A.owner);
const edges=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const vertexSet=f=>new Set([...edges(f)].flatMap(e=>before.M.edges.get(e).v??[]));
const named=(scope,owner,stamp,key)=>scope.F.filter(f=>scope.names.get(f.id)?.some(v=>v[1]===owner&&v[2]===stamp&&v[4]===key));
const selected=[];
for(const row of A.wrappers){
 const [s0,s1,first,last]=row.names.map(([,,owner,stamp,key])=>named(before,owner,stamp,key));
 const options=[];
 for(const a of s0)for(const b of s1){
  if(a.id===b.id)continue;
  for(const e of [...edges(a)].filter(i=>edges(b).has(i))){
   const old=before.M.edges.get(e);assert.equal(old.curve.type,'line');
   for(const c of first)for(const d of last){
    if(vertexSet(c).has(old.v[0])&&vertexSet(d).has(old.v[1]))options.push({e,old,faces:[a,b,c,d]});
   }
  }
 }
 assert.equal(options.length,1);
 const [choice]=options;
 const owned=named(after,A.owner,A.stamp,row.key);assert.equal(owned.length,1);
 const [f]=owned,neighbours=choice.faces.map(v=>after.F.find(q=>q.id===v.id));
 for(const n of neighbours)assert([...edges(n)].some(e=>edges(f).has(e)));
 selected.push({key:row.key,choice,f,neighbours});
}
const checks=[];
for(const s of selected){
 const {key,choice,f,neighbours}=s;
 const {e,old,faces}=choice;
 assert([f,...faces].every(q=>q.surface.type==='plane'));
 const n=faces.slice(0,2).map(q=>G.mul(q.surface.n,q.sameSense?1:-1));
 const u=[G.unit(G.sub(G.mul(n[0],G.dot(...n)),n[1])),G.unit(G.sub(G.mul(n[1],G.dot(...n)),n[0]))];
 const o=before.M.vertices.get(old.v[0]).p,w=old.curve.d;
 const pins=faces.slice(2).map(q=>q.surface);
 function predict(d,angle){
  return u.flatMap((v,j)=>{
   const o1=G.add(o,G.mul(v,j?d*Math.tan(angle):d));
   return pins.map(q=>G.add(o1,G.mul(w,G.dot(q.n,G.sub(q.p,o1))/G.dot(q.n,w))));
  });
 }
 function corners(s){
  const es=[...new Set([...edges(s.f)].flatMap(i=>after.M.edges.get(i).v??[]))];
  assert.equal(es.length,4);
  return es.map(i=>after.M.vertices.get(i).p);
 }
 function error(X,Y){return Math.max(...X.map(a=>Math.min(...Y.map(b=>G.dist(a,b)))));}
 const sample=predict(A.D1,A.D2),V=corners(s),other=selected.find(q=>q.key!==key);
 const maxError=Math.max(error(sample,V),error(V,sample));
 const crossed=error(sample,corners(other)),wrong=error(predict(A.D1+1e-6,A.D2),V);
 assert(maxError<T&&crossed>T&&wrong>T);
 checks.push({key,edge:e,face:f.id,supports:faces.map(q=>q.id),maxError,crossed,wrong});
}
assert.deepEqual(checks.map(q=>[q.edge,q.face]),[[92,794],[439,772]]);
console.log(JSON.stringify({archive:A,earlier:565,later:523,checks}));
