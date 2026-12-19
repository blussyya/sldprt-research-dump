'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,children,groups,witness]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),G=require(reader+'/src/geom/eval');
const {build}=require(reader+'/src/brep/native'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const json=x=>JSON.parse(fs.readFileSync(x));
const C=json(children),E=json(groups),N=json(witness), W=new Map(),scope=new Map();
const ck=(file,stream,at)=>[file,stream,at].join(':');
const keys=new Map(C.rows.map(r=>[ck(r.file,r.stream,r.at),r.words[2][0]]));
const original=new Map(C.groups.map(q=>[ck(q.file,q.stream,q.parent),q]));
for(const q of N)for(const w of q.witnesses)for(const x of w.checks){
 if(x.complete.length!==1||x.shiftedKeys.length)continue;
 const k=ck(q.file,q.stream,x.at);
 if(!scope.has(k))scope.set(k,[]);
 scope.get(k).push({fins:x.complete[0].fin,edge:x.complete[0].edge,atom:w.atom,archive:w.comparing,curve:x.complete[0].curve});
}
for(const q of E.groups){
 const g=original.get(ck(q.file,q.stream,q.parent)),ks=g.children.map(x=>keys.get(ck(q.file,q.stream,x[0])));
 const tests=q.rows.map((e,i)=>({i,rows:scope.get(ck(q.file,q.stream,e.at))??[]})).filter(r=>r.rows.length===1)
 .map(({i,rows:[r]})=>({...r,i,expected:ks[i]}));
 if(!tests.length)continue;
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push({stream:q.stream,code:q.code,parent:q.parent,owner:q.owner,stamp:g.stamp,keys:ks,tests});
}

function named(model){
 const N=new Map(model.nodes.map(n=>[n.index,n])),bodies=new Map(),faces=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const k=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  const owner=N.get(n.values.owner);
  if(k==='ATOM_ID_2001'&&owner?.name==='BODY'){
   const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
   if(v.length===1){
    if(!bodies.has(v[0]))bodies.set(v[0],[]);
    bodies.get(v[0]).push(n.values.owner);
   }
  }
  if(k==='FACE_ID_2001'&&owner?.type===14){
   const b=N.get(owner.values.shell||owner.values.front_shell)?.values.body;
   const v=N.get(n.values.fields[2])?.values?.values;
   if(v?.[0]!==72||v.length<5||!b)continue;
   if(!faces.has(b))faces.set(b,[]);
   faces.get(b).push({face:owner.values.node_id??owner.index,owner:v[1],stamp:v[2]>>>0,key:v[4]});
  }
 }
 return {bodies,faces};
}

const base=c=>c?.type==='trimmed'?base(c.basis):c;
function vertices(M,face){
 return [...new Set(face.loops.flatMap(l=>l.coedges.flatMap(e=>M.edges.get(e.edge)?.v??[])))]
         .map(id=>M.vertices.get(id)?.p).filter(Boolean);
}
function predict(t,q,A,B){
 const a=A.meta.bodies.get(t.atom),b=B.meta.bodies.get(t.atom);
 if(a?.length!==1||b?.length!==1)return {reason:'body'};
 const earlier=A.model.edges.get(t.edge),c=base(earlier?.curve);
 if(c?.type!=='line')return {reason:'not-line'};
 const walls=t.fins.map(id=>A.faces.get(id)?.surface);
 if(walls.some(f=>f?.type!=='plane'))return {reason:'not-two-planes'};
 const pa=earlier.v?.map(v=>A.model.vertices.get(v)?.p).filter(Boolean)??[];
 if(pa.length!==2)return {reason:'no-endpoints'};
 const labels=(B.meta.faces.get(b[0])??[]).filter(r=>r.owner===q.owner&&r.stamp===q.stamp);
 const d=c.d, ep=pa.map(v=>G.dot(G.sub(v,pa[0]),d)).sort((x,y)=>x-y);
 const hits=[],fams=new Set();
 for(const v of labels){
  const f=B.faces.get(v.face), s=f?.surface;
  if(!s)continue;
  fams.add(s.type);
  const vtx=vertices(B.model,f);
  let proof;
  if(s.type==='cylinder'){
   const parallel=G.norm(G.cross(d,s.a));
   const tangent=Math.max(...walls.map(w=>Math.abs(Math.abs(G.dot(G.sub(s.p,w.p),w.n))-s.r)));
   const normalError=Math.max(...walls.map(w=>Math.abs(G.dot(w.n,s.a))));
   if(parallel>1e-9||normalError>1e-9||tangent>1e-9)continue;
   proof={parallel,normalError,tangent};
  }else if(s.type==='plane'){
   const parallel=Math.abs(G.dot(s.n,d));
   if(parallel>1e-9||walls.some(w=>G.norm(G.cross(s.n,w.n))<1e-7))continue;
   const both=walls.map(w=>vtx.map(p=>({p,e:Math.abs(G.dot(G.sub(p,w.p),w.n))})).filter(k=>k.e<=1e-9));
   if(both.some(q=>q.length<2))continue;
   const wallSpans=both.map(q=>q.map(v=>G.dot(G.sub(v.p,pa[0]),d))).map(q=>Math.max(...q)-Math.min(...q));
   if(wallSpans.some(x=>x<=1e-9))continue;
   proof={parallel,planeResidual:Math.max(...both.flat().map(x=>x.e)),wallSpans};
  }else continue;
  const bounds=vtx.map(v=>G.dot(G.sub(v,pa[0]),d));
  const overlap=Math.min(ep[1],Math.max(...bounds))-Math.max(ep[0],Math.min(...bounds));
  hits.push({face:v.face,key:v.key,type:s.type,overlap,...proof});
 }
 const matches=hits.filter(v=>v.overlap>1e-9);
 return {matchingSupport:hits.length,observedFamilies:[...fams].sort(),labelCount:labels.length,matches};
}

const out=[];
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(b).digest('hex'),Q=W.get(h);
 if(!Q)continue;
 W.delete(h);
 const maps0=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),SS=P.streams(b,codec);
 for(const stream of new Set(Q.map(q=>q.stream))){
  const a=Q.filter(q=>q.stream===stream),name=maps0.streams.find(s=>s.id===stream).name;
  const raw=SS[name.replace(/-ResolvedFeatures$/,'-Partition')]??SS[name.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  const sections=P.sections(raw,0,codec).out;
  const wanted=new Set(a.flatMap(q=>q.tests.flatMap(t=>[t.archive[0]+':'+t.archive[1],t.archive[0]+':'+t.archive[2]])));
  const frames=new Map();
  function read(m,k){
   if(!wanted.has(k))return;
   try{
    const model=build(m);
    frames.set(k,{model,meta:named(m),faces:new Map(model.faces.map(f=>[f.id,f]))});
   }catch(e){frames.set(k,null);}
  }
  for(const [i,v]of sections.entries()){
   if(v.kind!=='partition'||!v.body)continue;
   const bytes=Buffer.from(v.body),parsed=XT.parse(bytes,true);
   if(parsed.error)continue;
   read(parsed,i+':null');
   if(sections[i+1]?.kind!=='deltas')continue;
   const r=delta(Buffer.from(sections[i+1].body),{bytes,parsed},XT,(g,V)=>{
    const k=i+':'+g.id;
    if(wanted.has(k))read({...parsed,nodes:[...V.values()]},k);
   });
   if(r.error||Object.keys(r.mismatch??{}).length)
    for(const k of frames.keys())if(k.startsWith(i+':'))frames.delete(k);
  }
  for(const q of a){
   const {tests,...meta}=q;
   const checked=tests.map(t=>{
    const [i,after,before]=t.archive,A=frames.get(i+':'+before),B=frames.get(i+':'+after);
    return {i:t.i,edge:t.edge,expected:t.expected,result:A&&B?predict(t,q,A,B):{reason:'no-replay'}};
   });
   out.push({file:h,...meta,checked});
  }
 }
}
if(W.size)throw Error('fixture missing');
console.log(JSON.stringify(out,null,1));
