'use strict';

// EXP-925. Select the earlier corner by all three native face claims, without positions.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_variable_vertex_claims.py'),root,maps]));
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,R.file+'.json.gz'))));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,ANGLE=1e-10,W=new Map();

function originalBytes(){
 for(const folder of ['test files original','test files new','test files online']){
  const dir=p.join(root,folder);
  for(const name of fs.readdirSync(dir,{recursive:true}).sort()){
   if(!name.toLowerCase().endsWith('.sldprt'))continue;
   const b=fs.readFileSync(p.join(dir,name));
   if(createHash('sha256').update(b).digest('hex')===R.file)return b;
  }
 }
 throw Error('missing fixture');
}

function snapshot(X,state){
 const N=new Map(X.nodes.map(n=>[n.index,n])),M=build(X),B=new Map(),F=new Map();
 for(const q of N.values()){
  if(q.type!==81)continue;
  const key=N.get(N.get(q.values.definition)?.values.identifier)?.values.string;
  const k=N.get(q.values.owner);
  if(!k||!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','FACE_ID_2001'].includes(key))continue;
  const nums=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(key==='FACE_ID_2001'&&k.type===14&&nums.length>=5){
   if(!F.has(k.index))F.set(k.index,[]);
   F.get(k.index).push([nums[0],nums[1],nums[2],nums[4]].join(':'));
  }else if(k.name==='BODY'&&nums.length===1){
   if(!B.has(k.index))B.set(k.index,{});
   B.get(k.index)[key]=nums[0];
  }
 }
 const pairs=[...B].filter(([,v])=>v.ATOM_ID_2001===R.bodyAtom);
 assert.equal(pairs.length,1);
 const [[body,v]]=pairs,modifier=v.LAST_BODY_MODIFYING_FEATURE_ID;
 assert.deepEqual(topology(X).errors,[]);
 const nativeFaces=new Map();
 for(const [i,keys] of F){
  const q=N.get(i),o=N.get(q.values.shell)??N.get(q.values.front_shell);
  if(o?.values.body!==body)continue;
  const n=q.values.section_node_id??q.values.node_id;
  const found=M.faces.filter(f=>f.body===body&&f.displayId===n);
  assert.equal(found.length,1);
  nativeFaces.set(found[0].id,keys);
 }
 const joints=new Map();
 for(const f of M.faces){
  if(f.body!==body)continue;
  const ids=new Set(f.loops.flatMap(l=>l.coedges.flatMap(e=>M.edges.get(e.edge).v??[])));
  for(const id of ids){
   if(!joints.has(id))joints.set(id,[]);
   joints.get(id).push({face:f.id,claims:nativeFaces.get(f.id)??[]});
  }
 }
 W.set(state,{body,modifier,joints});
}

const partition=P.sections(P.streams(originalBytes())[ix.streams[R.stream].name.replace(/-ResolvedFeatures$/,'-Partition')],0).out;
for(const [i,q] of partition.entries()){
 if(q.kind!=='partition'||partition[i+1]?.kind!=='deltas')continue;
 const b=Buffer.from(q.body),parsed=XT.parse(b,true);
 assert(!parsed.error);
 const result=delta(Buffer.from(partition[i+1].body),{bytes:b,parsed},XT,(g,live)=>{
  if(g.id===13861)assert.equal(g.to,13909);
  if(![13909,13994,14100,13861].includes(g.id))return;
  snapshot({...parsed,nodes:[...live.values()]},g.id);
 });
 assert(!result.error&&!Object.keys(result.mismatch??{}).length);
}

function select(S,claims,withSlot=true){
 const keys=claims.map(c=>[c.kind,c.owner,c.stamp,withSlot?c.slot:''].join(':'));
 const hits=[];
 for(const [id,faces] of S.joints){
  const candidates=keys.map(k=>faces.filter(f=>f.claims.some(v=>withSlot?v===k:v.startsWith(k))).map(f=>f.face));
  for(const a of candidates[0])for(const b of candidates[1])for(const c of candidates[2]){
   if(a===b||a===c||b===c)continue;
   hits.push({vertex:id,faces:[a,b,c]});
  }
 }
 return hits;
}

const source=W.get(13909),after=W.get(13861);
assert.equal(source.modifier,129);assert.equal(after.modifier,R.owner);
const reference=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP924/checked.json')));
assert.equal(reference.file,R.file);
const cases=[];
for(const [i,r] of R.records.entries()){
 const H=select(source,r.claims);
 assert.equal(H.length,1);
 const [q]=H,geom=reference.cases.find(v=>v.name===r.name&&v.valueAt===r.valueAt);
 assert.equal(q.vertex,geom.oldVertex);
 const controls={
  changedSlots:select(source,r.claims.map(c=>({...c,slot:c.slot+1}))).map(x=>x.vertex),
  withoutSlots:select(source,r.claims,false).map(x=>x.vertex),
  changedStamps:select(source,r.claims.map(c=>({...c,stamp:c.stamp+1}))).length,
  sameClaimsInResult:select(after,r.claims).length,
  previousStates:[13994,14100].map(id=>select(W.get(id),r.claims).length),
 };
 assert(!controls.changedSlots.includes(q.vertex));assert.equal(controls.changedStamps,0);
 const next=R.records[(i+1)%R.records.length],moved=select(source,next.claims);
 assert(moved.every(x=>x.vertex!==q.vertex));
 cases.push({...r,prediction:q,controls});
}

assert.equal(new Set(cases.map(x=>x.prediction.vertex)).size,10);
console.log(JSON.stringify({file:R.file,stream:R.stream,feature:R.owner,bodyAtom:R.bodyAtom,state:13909,cases},null,2));
