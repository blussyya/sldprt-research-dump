'use strict';

// EXP-923. Keep native feature claims separate from coincident cone geometry.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib');
const {execFileSync}=require('node:child_process'),{createHash}=require('node:crypto');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0);
const same=(a,b)=>a.every((v,i)=>Object.is(v,b[i]));

function witnesses(M,F,Q){
 const hit=[];
 for(const f of F){
  const S=f.surface;
  if(S.type!=='cone'||dot(S.a,Q.axis)<1-A||Math.abs(S.angle-Q.halfAngle)>A)continue;
  const apex=S.p.map((v,i)=>v-S.a[i]*S.r/Math.tan(S.angle));
  if(dist(apex,Q.apex)>T||f.loops.length!==2)continue;
  const tip=f.loops.filter(L=>L.coedges.length===0&&L.vertex);
  const rim=f.loops.filter(L=>L.coedges.length===1);
  if(tip.length!==1||rim.length!==1)continue;
  const v=M.vertices.get(tip[0].vertex)?.p;
  if(!v||dist(v,Q.apex)>T)continue;
  const [{edge}]=rim[0].coedges,e=M.edges.get(edge);
  let C=e?.curve;
  while(C?.type==='trimmed')C=C.basis;
  if(C?.type!=='circle'||Math.abs(dot(C.n,Q.axis))<1-A||
     dist(C.c,Q.base)>T||Math.abs(C.r-Q.radius)>T||e.v?.some(Boolean))continue;
  const B=F.filter(g=>g.id!==f.id&&g.loops.some(L=>L.coedges.some(a=>a.edge===edge)));
  if(B.length!==1||B[0].surface.type!=='cylinder')continue;
  const [b]=B,D=b.surface;
  if(Math.abs(D.r-C.r)>T||Math.abs(dot(D.a,Q.axis))<1-A)continue;
  const P=D.p.map((v,i)=>v-Q.base[i]),al=dot(P,Q.axis);
  const radial=Math.hypot(...P.map((v,i)=>v-al*Q.axis[i]));
  if(radial>T)continue;
  hit.push({face:f.id,rim:edge,apex:tip[0].vertex,bore:b.id,halfAngleErrorRad:Math.abs(S.angle-Q.halfAngle),
            maxMetres:Math.max(dist(apex,Q.apex),dist(v,Q.apex),dist(C.c,Q.base),Math.abs(C.r-Q.radius),radial),
            exactTip:same(v,Q.apex),exactRim:same(C.c,Q.base)&&Object.is(C.r,Q.radius)});
 }
 return hit;
}

function tags(N){
 const A=new Map(),M=new Map(),F=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','FACE_ID_2001'].includes(key))continue;
  const owner=n.values.owner,values=n.values.fields.flatMap(j=>{
   const v=N.get(j);return v?.type===82?Array.from(v.values.values):[];
  });
  if(key==='FACE_ID_2001'&&N.get(owner)?.type===14&&values.length>=5){
   if(!F.has(owner))F.set(owner,[]);
   F.get(owner).push(values);
  }
  if(values.length!==1||N.get(owner)?.name!=='BODY')continue;
  (key==='ATOM_ID_2001'?A:M).set(owner,values[0]);
 }
 return [A,M,F];
}

const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const D=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP814/read_legacy_revolution.py'),root,maps,'-'],{maxBuffer:16777216}));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,D.file+'.json.gz'))));
let raw;
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const f of fs.readdirSync(path,{recursive:true})){
  if(!f.toLowerCase().endsWith('.sldprt'))continue;
  const bytes=fs.readFileSync(p.join(path,f));
  if(createHash('sha256').update(bytes).digest('hex')===D.file)raw=bytes;
 }
}
if(!raw)throw Error('missing input');
const K=new Map();
for(const q of D.cases){if(!K.has(q.stream))K.set(q.stream,[]);K.get(q.stream).push(q);}
const out=[];
const pack=P.streams(raw);
for(const [stream,needs] of K){
 const b=pack[ix.streams[stream].name.replace(/-ResolvedFeatures$/,'-Partition')];
 const links=new Map();
 const cases=needs.map(a=>({owner:a.feature,previous:0,states:[],control:0}));
 const S=P.sections(b,0).out;
 function take(V,state,segment,to){
  links.set(segment+':'+state,to);
  let witnessed=false;
  const N=new Map(V.nodes.map(x=>[x.index,x])),[atoms,owners,claims]=tags(N);
  if(!atoms.size)return;
  const Q=build(V),byBody=new Map(),refs=new Map();
  for(const n of N.values()){
   if(n.type!==14)continue;
   const body=N.get(n.values.shell)?.values.body??N.get(n.values.front_shell)?.values.body;
   if(!atoms.has(body))continue;
   const k=body+':'+(n.values.section_node_id??n.values.node_id);
   if(refs.has(k))throw Error('ambiguous display id within a body');
   refs.set(k,claims.get(n.index)??[]);
  }
  for(const f of Q.faces){
   if(!atoms.has(f.body))continue;
   if(!byBody.has(f.body))byBody.set(f.body,[]);
   byBody.get(f.body).push(f);
  }
  for(const [j,a] of needs.entries()){
   const A=cases[j];
   for(const [body,F] of byBody){
    const modifier=owners.get(body)??null;
    A.previous+=modifier===a.feature;
    const H=witnesses(Q,F,a);
    for(const h of H){
     witnessed=true;
     const f=F.find(f=>f.id===h.face),k=f.body+':'+f.displayId;
     A.states.push({state,segment,modifier,atom:atoms.get(body),...h,claims:refs.get(k)??[]});
    }
    for(const shift of [1e-6,-1e-6]){
     A.control+=witnesses(Q,F,{...a,radius:a.radius+shift}).length;
    }
   }
  }
  if(witnessed&&topology(V).errors.length)throw Error('native topology failed');
 }
 for(const [j,q] of S.entries()){
  if(q.kind!=='partition')continue;
  const b0=Buffer.from(q.body),base=XT.parse(b0,true);
  if(base.error)throw Error(base.error);
  take(base,'final:'+j,j,null);
  if(S[j+1]?.kind!=='deltas')continue;
  const audit=delta(Buffer.from(S[j+1].body),{bytes:b0,parsed:base},XT,(g,live)=>{
   if(g.prev===0&&g.header[4]===0)links.set(j+':final:'+j,g.id);
   take({...base,nodes:[...live.values()]},g.id,j,g.to);
  });
  if(audit.error||Object.keys(audit.mismatch??{}).length)throw Error(JSON.stringify(audit.error??audit.mismatch));
 }
 for(const q of cases){
  const good=q.states.filter(n=>n.modifier===q.owner);
  if(good.length!==q.previous)throw Error('owning-state drift');
  for(const n of q.states){
   const marks=n.claims.filter(v=>v[0]===74);
   if(marks.length!==1)throw Error('cone claim ambiguous');
   const [m]=marks;
   n.featureClaim=m[1];n.featureStamp=m[2];
   n.sameOwner=n.featureClaim===q.owner;
   delete n.claims;
   if(n.sameOwner&&good.length!==1)throw Error('unexpected new owner');
   n.earlierOwnerOnChain=false;
   if(!n.sameOwner||n.modifier===q.owner)continue;
   const seen=new Set();
   for(let to=links.get(n.segment+':'+n.state);to;to=links.get(n.segment+':'+to)){
    if(seen.has(to))throw Error('replay ancestry cycle');
    seen.add(to);
    if(good.some(g=>g.segment===n.segment&&g.state===to)){
     n.earlierOwnerOnChain=true;
     break;
    }
   }
  }
 }
 out.push({stream,cases});
}
const C=out.flatMap(x=>x.cases),H=C.flatMap(x=>x.states);
const totals={
 profiles:C.length,owner: C.filter(x=>x.previous>0).length, absentOwner:C.filter(x=>x.previous===0).length,
 unownedGeom:C.filter(x=>x.previous===0&&x.states.length>0).length,
 wrongClaim:H.filter(x=>!x.sameOwner).length,
 carry:H.filter(x=>x.sameOwner&&!C.some(q=>q.owner===x.modifier&&q.states.includes(x))).length,
 carryWithAncestor:H.filter(x=>x.earlierOwnerOnChain).length,
 wrongRadius:C.reduce((a,q)=>a+q.control,0),
};
if(JSON.stringify([totals.profiles,totals.owner,totals.unownedGeom,totals.wrongClaim,totals.carry,totals.wrongRadius])!==
 JSON.stringify([150,50,22,57,109,0]))throw Error('unexpected overlap or incorrect ownership');
console.log(JSON.stringify({file:D.file,totals,out},null,2));
