'use strict';

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,checked]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(fs.readFileSync(checked));
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
const C=new Map([[126,[38932,38827,238]],[1589,[42606,42599,1748]],[822,[43006,42897,800]],
                 [751,[43041,43018,738]],[1744,[45710,45330,1182]],[1592,[45982,45979,1224]]]);
const W=new Set([...C.values()].flatMap(v=>v.slice(0,2)));
const dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const scale=(a,t)=>a.map(v=>v*t);
const dist=(a,b)=>Math.hypot(...sub(a,b));
const around=(a,b,t)=>Math.abs(a-b)<=t;
const axis=(a,b)=>around(Math.abs(dot(a,b)),1,A);
const edgeIds=f=>new Set(f.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
const planeDistance=(S,Q)=>Math.abs(dot(sub(Q,S.p),S.n));
const samePlane=(S,Q)=>axis(S.n,Q.n)&&planeDistance(S,Q.p)<=T;
const curve=e=>{let C=e.curve;while(C?.type==='trimmed')C=C.basis;return C;};
const surface=f=>JSON.stringify(f.surface);

function attrs(V){
 const N=new Map(V.nodes.map(q=>[q.index,q])),a=new Map(),f=new Map();
 for(const q of V.nodes){
  if(q.type!==81)continue;
  const key=N.get(N.get(q.values.definition)?.values?.identifier)?.values?.string;
  if(key!=='ATOM_ID_2001'&&key!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const value=q.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(value.length===1)(key==='ATOM_ID_2001'?a:f).set(q.values.owner,value[0]);
 }
 return [a,f];
}

function snapshot(V,g){
 if(topology(V).errors.length)throw Error('native topology at '+g.id);
 const M=build(V),[a,f]=attrs(V);
 return {M,a,f,to:g.to,nodes:V.nodes};
}

function scoped(s,feature,id){
 const ids=[...s.a].filter(([k,v])=>v===id&&s.f.get(k)===feature);
 if(ids.length!==1)throw Error('wrong native owner '+feature);
 const [b]=ids[0],faces=s.M.faces.filter(v=>v.body===b);
 const edges=new Map();
 for(const f of faces)for(const j of edgeIds(f)){
  if(!edges.has(j))edges.set(j,[]);
  edges.get(j).push(f);
 }
 return {...s,faces,edges,body:b};
}

function filletCylinder(after,before,f,r){
 const S=f.surface,W=edgeIds(f);
 if(S.type!=='cylinder'||!around(S.r,r,T))return null;
 const G=[...new Set([...W].flatMap(i=>after.edges.get(i)))].filter(q=>q.id!==f.id).map(q=>q.surface);
 const H=G.filter(q=>q.type==='plane'&&Math.abs(dot(q.n,S.a))<=A&&around(planeDistance(q,S.p),r,T));
 const P=H.filter((q,j)=>!H.slice(0,j).some(v=>samePlane(q,v)));
 if(P.length!==2)return null;
 const X=[...W].flatMap(i=>(after.M.edges.get(i).v??[]).map(j=>after.M.vertices.get(j).p)).map(v=>dot(v,S.a));
 const hits=[];
 for(const [id,faces] of before.edges){
  if(faces.length!==2||faces.some(q=>q.surface.type!=='plane'))continue;
  const Q=faces.map(q=>q.surface),e=before.M.edges.get(id),L=curve(e);
  if(L?.type!=='line'||!e.v?.every(j=>j&&before.M.vertices.has(j))||!axis(L.d,S.a))continue;
  if(![Q,[...Q].reverse()].some(w=>w.every((v,j)=>samePlane(P[j],v))))continue;
  const Y=e.v.map(j=>dot(before.M.vertices.get(j).p,S.a));
  const overlap=Math.min(Math.max(...X),Math.max(...Y))-Math.max(Math.min(...X),Math.min(...Y));
  if(overlap>T)hits.push(id);
 }
 return hits.length===1?{face:f.id,earlier:hits[0],maxMetres:Math.max(Math.abs(S.r-r),...P.map(q=>Math.abs(planeDistance(q,S.p)-r)))}:null;
}

function filletTorus(after,before,f,r){
 const S=f.surface;
 if(S.type!=='torus'||!around(S.r,r,T))return null;
 const hits=[];
 for(const [id,F] of before.edges){
  if(F.length!==2)continue;
  const C=curve(before.M.edges.get(id)),U=F.find(q=>q.surface.type==='cylinder'),V=F.find(q=>q.surface.type==='plane');
  if(C?.type!=='circle'||!U||!V||!axis(C.n,S.a)||!axis(U.surface.a,S.a)||!axis(V.surface.n,S.a))continue;
  const along=scale(V.surface.n,r);
  const centreError=dist(sub(C.c,along),S.c);
  const R=C.r-r;
  if(centreError>T||!around(R,S.R,T))continue;
  const rings=[...edgeIds(f)].map(k=>curve(after.M.edges.get(k)));
  if(rings.length!==2||rings.some(k=>k.type!=='circle'||!axis(k.n,S.a)))continue;
  const errors=rings.map(k=>Math.min(Math.max(dist(k.c,C.c),Math.abs(k.r-R)),
                                     Math.max(dist(k.c,S.c),Math.abs(k.r-C.r))));
  if(Math.max(...errors)>T)continue;
  hits.push({face:f.id,earlier:id,maxMetres:Math.max(...errors,centreError,Math.abs(R-S.R),Math.abs(r-S.r))});
 }
 return hits.length===1?hits[0]:null;
}

function bevel(after,before,f,d,other,dual){
 const C=f.surface;
 if(C.type!=='plane')return null;
 const old=new Set(before.faces.map(surface)),W=edgeIds(f);
 const supports=[...new Set([...W].flatMap(i=>after.edges.get(i)))].filter(q=>
  q.id!==f.id&&q.surface.type==='plane'&&old.has(surface(q))&&
  Math.abs(dot(q.surface.n,C.n))>A&&Math.abs(dot(q.surface.n,C.n))<1-A);
 if(supports.length!==2)return null;
 let maxMetres=0,maxCosine=0;
 for(const q of supports){
  const S=q.surface,outer=edgeIds(q);
  const vertical=Math.abs(S.n[2])<A;
  if(dual&&!vertical&&Math.abs(S.n[2])<1-A)return null;
  const d0=dual&&!vertical?other:d;
  const c0=dual?(vertical?other:d)/Math.hypot(d,other):Math.cos(other);
  const ce=Math.abs(Math.abs(dot(C.n,S.n))-c0);
  if(ce>A)return null;
  let touch=0,offset=0;
  const vertices=[...W].flatMap(i=>(after.M.edges.get(i).v??[]).map(j=>after.M.vertices.get(j).p));
  for(const v of vertices){
   const x=planeDistance(S,v),err=Math.min(x,Math.abs(x-d0));
   if(err>T)return null;
   maxMetres=Math.max(maxMetres,err);
   if(x<=T)touch++;
   else offset++;
  }
  for(const i of W)if(outer.has(i)){
   if((after.M.edges.get(i).v??[]).some(j=>planeDistance(S,after.M.vertices.get(j).p)>T))return null;
  }
  if(!touch||!offset)return null;
  maxCosine=Math.max(maxCosine,ce);
 }
 if(dual&&supports.filter(q=>Math.abs(q.surface.n[2])<A).length!==1)return null;
 return {face:f.id,supports:supports.map(q=>q.id),maxMetres,maxCosine};
}

function compare(states){
 const results=[];
 for(const [owner,[a,z,earlier]] of C){
  const row=K.features[owner],post=states.get(a),pre=states.get(z);
  if(!post||!pre)throw Error('missing state pair '+owner);
  const B=scoped(pre,earlier,row.atom),A=scoped(post,owner,row.atom);
  const old=new Set(B.faces.map(surface)),newFaces=A.faces.filter(q=>!old.has(surface(q)));
  if(newFaces.length!==row.count)throw Error('new surface count for '+owner);
  const d=row.parameters[0][2],v=row.parameters[1]?.[2],dual=owner===1744;
  const mode=owner===126?filletCylinder:owner===751?filletTorus:bevel;
  const accept=newFaces.map(f=>mode(A,B,f,d,v,dual));
  if(accept.some(x=>!x)||new Set(accept.map(x=>x.earlier??x.face)).size!==row.count)
   throw Error('unmatched support or earlier edge for '+owner+' '+JSON.stringify(accept));
  const controls=[
   newFaces.filter(f=>mode(A,B,f,d+1e-6,v,dual)).length,
   v===undefined?null:newFaces.filter(f=>mode(A,B,f,dual?v:d,dual?d:v+1e-5,dual)).length
  ];
  if(controls.some(Boolean))throw Error('shifted dimensions fit');
  const numbers=new Set(row.components.map(x=>x[3])),aliases=[A,B].map(S=>[...S.edges].filter(([j])=>{
   const q=S.nodes.find(n=>n.index===j);
   return [j,q?.values.node_id,q?.values.section_node_id].some(k=>numbers.has(k));
  }).map(x=>x[0]));
  if(aliases.flat().length)throw Error('local keys alias native edge fields');
  results.push({feature:owner,earlier,bodyAtom:row.atom,states:[a,z],faces:[A.faces.length,B.faces.length],
                nativeKeyAliases:aliases.map(x=>x.length),controls,rows:accept});
 }
 return {rows:results,maxMetres:Math.max(...results.flatMap(q=>q.rows.map(x=>x.maxMetres))),
         maxCosine:Math.max(...results.flatMap(q=>q.rows.map(x=>x.maxCosine??0)))};
}

let checkedPart=false;
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(checkedPart||!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex');
  if(h!==K.file)continue;
  checkedPart=true;
  const stream=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[K.stream];
  const file=P.streams(bytes),raw=Buffer.from(file[stream.name]);
  for(const row of Object.values(K.features))for(const [at,,v] of row.parameters)
   if(raw.readDoubleLE(at)!==v)throw Error('archive changed');
  const parts=P.sections(file[stream.name.replace(/-ResolvedFeatures$/,'-Partition')],0),states=new Map();
  if(parts.error)throw Error('partition framing');
  for(const [j,b] of parts.out.entries()){
   const h=parts.out[j+1];
   if(b.kind!=='partition'||h?.kind!=='deltas')continue;
   const bytes=Buffer.from(b.body),parsed=XT.parse(bytes,true);
   if(parsed.error)throw Error('partition parse');
   const d=delta(Buffer.from(h.body),{bytes,parsed},XT,(g,live)=>{
    if(W.has(g.id)){
     if(states.has(g.id))throw Error('duplicate state');
     states.set(g.id,snapshot({...parsed,nodes:[...live.values()]},g));
    }
   });
   if(d.error||Object.keys(d.mismatch??{}).length)throw Error('native replay '+JSON.stringify(d.error??d.mismatch));
  }
  if(states.size!==W.size)throw Error('missing native states');
  console.log(JSON.stringify(compare(states)));
 }
}
if(!checkedPart)throw Error('missing fixture');
