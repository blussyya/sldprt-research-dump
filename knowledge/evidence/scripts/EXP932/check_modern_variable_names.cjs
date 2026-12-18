'use strict';

// EXP-932. Recover the later variable fillet selections and test what the zero-radius rows denote.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const R=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_modern_variable_names.py'),root,maps]));
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,R.file+'.json.gz'))));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval'));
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
   F.get(k.index).push([nums[0],nums[1],nums[2],nums[4]]);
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
 W.set(state,{body,modifier,joints,edgeFaces,nativeFaces,edges:M.edges,model:M,allAtoms:[...B.values()].map(x=>x.ATOM_ID_2001).filter(Boolean)});
}

const pack=P.streams(originalBytes())[ix.streams[R.stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
const partition=P.sections(pack,0).out;
assert(partition[0]?.kind==='partition'&&partition[1]?.kind==='deltas');
const original=Buffer.from(partition[0].body),parsed=XT.parse(original,true);
assert(!parsed.error);
snapshot(parsed,'final');
const result=delta(Buffer.from(partition[1].body),{bytes:original,parsed},XT,(g,live)=>{
 if(g.prev===0&&g.header[4]===0)assert.equal(g.id,6430);
 if(g.id!==6430)return;
 snapshot({...parsed,nodes:[...live.values()]},g.id);
});
assert(!result.error&&!Object.keys(result.mismatch??{}).length);

const B=W.get(6430),A=W.get('final');
assert.equal(A.modifier,R.owner);
const tags=new Map();
function actual(S,f,q,withRoles=true){
 return (S.nativeFaces.get(f)??[]).filter(x=>x[1]===q.source&&x[2]===q.stamp&&(!withRoles||x[3]===q.role));
}
function select1(S,row,withRoles=true){
 const Q=row.fields,hits=[];
 for(const [id,faces] of S.joints){
  const C=Q.map(q=>faces.flatMap(x=>actual(S,x.face,q,withRoles).map(z=>[x.face,z[0]])));
  for(const a of C[0])for(const b of C[1])for(const c of C[2]){
   if(new Set([a[0],b[0],c[0]]).size!==3)continue;
   hits.push({vertex:id,faces:[a,b,c]});
  }
 }
 return hits;
}

function select2(S,row,withRoles=true){
 const Q=row.fields,hits=[];
 for(const [id,F] of S.edgeFaces){
  if(F.size!==2)continue;
  const e=S.edges.get(id);
  if(!e.v?.every(Boolean))continue;
  const [s0,s1]=[...F];
  for(const side of [[s0,s1],[s1,s0]]){
   const sides=side.map((x,i)=>actual(S,x,Q[i],withRoles));
   if(!sides.every(z=>z.length===1))continue;
   const [a,b]=e.v;
   for(const W of [[a,b],[b,a]]){
    const cap=W.map((v,i)=>S.joints.get(v).filter(z=>!F.has(z.face))
                 .flatMap(z=>actual(S,z.face,Q[i+2],withRoles).map(n=>[z.face,n[0]])));
    if(!cap.every(z=>z.length===1))continue;
    hits.push({edge:id,curve:e.curve.type,vertices:W,
               faces:[[side[0],sides[0][0][0]],[side[1],sides[1][0][0]],cap[0][0],cap[1][0]]});
   }
  }
 }
 return hits;
}

function record(F,Q){
 for(const [i,[,type]]of F.entries()){
  const k=Q[i].tag,v=tags.get(k)??new Set();
  v.add(type);tags.set(k,v);
 }
}

const vertices=[],edges=[];
for(const q of R.vertices){
 const hit=select1(B,q),result=select1(A,q),roleFree=select1(B,q,false);
 assert.equal(hit.length,1);
 const [S]=hit;record(S.faces,q.fields);
 const savedError=G.dist(q.centre,B.model.vertices.get(S.vertex).p);
 const retainedPositionError=result.map(v=>G.dist(q.centre,A.model.vertices.get(v.vertex).p));
 const {centre,radius,...fields}=q;
 if(radius===0){
  assert(savedError<=T&&retainedPositionError.length===1&&retainedPositionError[0]<=T);
 }else assert(savedError>T&&retainedPositionError.length===0);
 const shifted=select1(B,{fields:q.fields.map(v=>({...v,role:v.role+1}))}).map(x=>x.vertex);
 assert(!shifted.includes(S.vertex));
 vertices.push({...fields,zero:radius===0,selected:S,roleFree:roleFree.map(x=>x.vertex),
                coordinatesError:savedError,retained:result.map(x=>x.vertex),retainedPositionError,shifted});
}

for(const [i,q]of R.edges.entries()){
 const H=select2(B,q),roleFree=select2(B,q,false);
 assert.equal(H.length,1);
 const [x]=H;record(x.faces,q.fields);
 assert.deepEqual(x.vertices,vertices.slice(2*i,2*i+2).map(q=>q.selected.vertex));
 const shifted=select2(B,{fields:q.fields.map(v=>({...v,role:v.role+1}))}).map(a=>a.edge);
 assert(!shifted.includes(x.edge));assert.notEqual(q.savedWord,x.edge);
 edges.push({...q,selected:x,roleFree:roleFree.map(x=>[x.edge,...x.vertices]),shifted});
}
const {vertices:_x,edges:_y,...data}=R;
console.log(JSON.stringify({...data,state:'final',prior:6430,nativeCompanionHits:[B,A].map(S=>S.allAtoms.includes(R.edges[0].companion)),
 tags:[...tags].map(([k,v])=>[k,[...v]]),vertices,edges},null,2));
