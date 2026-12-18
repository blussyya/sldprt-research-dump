'use strict';

// EXP-926. Select and order the old straight edges by their four archived face claims.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_variable_edge_claims.py'),root,maps]));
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
 const edgeFaces=new Map();
 for(const f of M.faces){
  if(f.body!==body)continue;
  for(const l of f.loops)for(const q of l.coedges){
   if(!edgeFaces.has(q.edge))edgeFaces.set(q.edge,new Set());
   edgeFaces.get(q.edge).add(f.id);
  }
 }
 W.set(state,{body,modifier,joints,edgeFaces,nativeFaces,edges:M.edges});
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

const shape=W.get(13909);
assert.equal(shape.modifier,129);
const exact=JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP925/checked.json')));
assert.equal(exact.bodyAtom,R.bodyAtom);
assert.equal(exact.file,R.file);

function select(S,names,withRoles){
 const ids=names.map(q=>[q.kind,q.owner,q.stamp,withRoles?q.role:''].join(':'));
 const matches=(f,k)=>(S.nativeFaces.get(f)??[]).some(x=>withRoles?x===k:x.startsWith(k));
 const out=[];
 for(const [id,F] of S.edgeFaces){
  const e=S.edges.get(id);
  if(e.curve.type!=='line'||!e.v?.every(Boolean)||F.size!==2)continue;
  const pair=[...F],sides=[pair,[...pair].reverse()].find(x=>x.every((f,i)=>matches(f,ids[i])));
  if(!sides)continue;
  const E0=e.v[0],E1=e.v[1];
  for(const ordered of [[E0,E1],[E1,E0]]){
   const cap=ordered.map((v,j)=>S.joints.get(v).filter(f=>!F.has(f.face)&&matches(f.face,ids[2+j])).map(f=>f.face));
   if(cap.some(z=>z.length!==1))continue;
   out.push({edge:id,vertices:ordered,sideFaces:sides,capFaces:cap.flat()});
  }
 }
 return out;
}

const results=[];
for(const row of R.edges){
 const C=select(shape,row.names,true);
 assert.equal(C.length,1);
 const [proof]=C;
 assert.deepEqual(proof.vertices,exact.cases.slice(2*row.index,2*row.index+2).map(x=>x.prediction.vertex));
 const swapped=[...row.names.slice(0,2),row.names[3],row.names[2]],reversed=select(shape,swapped,true);
 assert.equal(reversed.length,1);
 assert.equal(reversed[0].edge,proof.edge);
 assert.deepEqual(reversed[0].vertices,[...proof.vertices].reverse());
 const states=[13994,14100,13861].map(id=>select(W.get(id),row.names,true).length);
 const rolePlus=select(shape,row.names.map(q=>({...q,role:q.role+1})),true);
 const stampPlus=select(shape,row.names.map(q=>({...q,stamp:q.stamp+1})),true);
 assert(!rolePlus.some(x=>x.edge===proof.edge)&&stampPlus.length===0);
 results.push({record:row,proof,states,rolePlus,
               roleFree:select(shape,row.names,false).map(x=>[x.edge,...x.vertices])});
}
assert.equal(new Set(results.map(q=>q.proof.edge)).size,5);
const {edges,...header}=R;
console.log(JSON.stringify({...header,state:13909,results},null,2));
