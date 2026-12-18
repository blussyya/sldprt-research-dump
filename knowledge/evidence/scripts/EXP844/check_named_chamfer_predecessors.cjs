'use strict';

// EXP-844. Select the sharp predecessors using only the names and earlier native state.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP840/read_asymmetric_chamfer.py'),root,maps,'-']));
const K={[Q.file.slice(0,8)]:[Q.stream,Q.feature,Q.distanceAt,Q.distance]};
const XT=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,A=1e-10;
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

const add=(a,b)=>a.map((x,j)=>x+b[j]);
function permanentFaces(B){
 const N=new Map(B.nodes.map(q=>[q.index,q])),out=new Map();
 for(const e of B.nodes){
  if(e.type!==81)continue;
  const label=N.get(N.get(e.values.definition)?.values?.identifier)?.values?.string;
  if(label!=='FACE_ID_2001')continue;
  const face=N.get(e.values.owner);
  if(face?.type!==14||(N.get(face.values.shell)?.values.body??N.get(face.values.front_shell)?.values.body)!==B.body)continue;
  const w=N.get(e.values.fields[2])?.values?.values;
  if(w?.length<5)continue;
  const k=face.values.node_id;
  if(!out.has(k))out.set(k,[]);
  out.get(k).push(w);
 }
 return out;
}
function earlierEdges(B,labels){
 const at=new Map(),out=[];
 for(const [j,faces] of B.edges)for(const p of (B.M.edges.get(j).v??[]).filter(Boolean)){
  if(!at.has(p))at.set(p,new Set());
  for(const f of faces)if(labels.has(f.id))at.get(p).add(f.id);
 }
 for(const [id,faces] of B.edges){
  const edge=B.M.edges.get(id);
  if(faces.length!==2||curve(edge).type!=='line'||edge.v?.length!==2||edge.v.some(p=>!p)||
     faces.some(v=>v.surface.type!=='plane'))continue;
  const fins=faces.map(v=>[v,v.loops.flatMap(L=>L.coedges).find(e=>e.edge===id)]);
  const plus=fins.find(q=>q[1]?.sense===true)?.[0],minus=fins.find(q=>q[1]?.sense===false)?.[0];
  if(!plus||!minus)continue;
  const ends=edge.v.map(v=>[...(at.get(v)??[])]);
  out.push({edge,plus,minus,ends,all:[...new Set(ends.flat())]});
 }
 return out;
}
const rows=[],seen=new Set();
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(bytes).digest('hex'),k=h.slice(0,8);
  if(!K[k]||seen.has(k))continue;
  seen.add(k);
  const [stream,feature,at,r]=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
  const S=P.streams(bytes),root=Buffer.from(S[n]);
  if(root.readDoubleLE(at)!==r)throw Error('radius drift');
  const centres=[31,55].map(off=>Array.from({length:3},(_,j)=>root.readDoubleLE(at+off+8*j)));
  const part=P.sections(S[n.replace(/-ResolvedFeatures$/,'-Partition')],0),keep=[],priors=new Map(),out=[];
  function now(V,g) {
   const [at,f]=attrs(V);
   const body=[...f].filter(([,j])=>j===feature);
   const incoming=priors.get(g.id);
   if(!body.length&&!incoming)return;
   const X=snapshot(V,g);
   for(const [b] of body){
    const s=scoped(X,feature,at.get(b));
    keep.push({scope:s,id:g.id,body:b,atom:at.get(b),to:g.to,feature});
    if(g.to)priors.set(g.to,X);
   }
   if(incoming)priors.set(g.id,X);
  }
  for(const [j,sec] of part.out.entries()){
   if(sec.kind!=='partition')continue;
   const b=Buffer.from(sec.body),parsed=XT.parse(b,true);
   if(parsed.error)throw Error(parsed.error);
   const next=part.out[j+1],id='final:'+j;
   now(parsed,{id,to:null});
   if(next?.kind!=='deltas')continue;
   const res=delta(Buffer.from(next.body),{bytes:b,parsed},XT,(g,live)=>{
    const V={...parsed,nodes:[...live.values()]};
    if(g.prev===0&&g.header[4]===0&&keep.some(t=>t.id===id)){
      for(const t of keep.filter(t=>t.id===id))t.to=g.id;
      priors.set(g.id,1);
    }
    now(V,g);
   });
   if(res.error||Object.keys(res.mismatch??{}).length)throw Error(JSON.stringify(res.error??res.mismatch));
  }
  for(const a of keep){
   const X=priors.get(a.to),A=a.scope;
   if(!X||!X.a.has(a.body)){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingPrevious:true});continue;}
   const owner=X.f.get(a.body);
   if(!owner){out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,missingOwner:true});continue;}
   const B=scoped(X,owner,X.a.get(a.body));
   const old=new Set(B.faces.map(surface)),newFaces=A.faces.filter(v=>!old.has(surface(v)));
   const names=Object.fromEntries([...new Set(newFaces.map(v=>v.surface.type))].map(t=>[t,newFaces.filter(v=>v.surface.type===t).length]));
   const desc=[], attrs0=permanentFaces(B);
   const beforeNamed=earlierEdges(B,attrs0);
   const fit=(x,y)=>x[0]===y[1]&&x[1]===y[2]&&x[2]===y[4];
   const has=(id,name)=>attrs0.get(id)?.some(v=>fit(name,v))??false;
   const touch=(ids,n)=>ids.some(id=>has(id,n));
   const matches=(C,N)=>!C?false:N.every(n=>touch(C.all,n));
   for(const row of Q.rows){
    const names=row.nameFrames.map(([addr,kind,id,key])=>{
     const stamp=root.readUInt32LE(addr+12);
     return [id,stamp,key];
    });
    const unordered=beforeNamed.filter(o=>matches(o,names));
    const choose=(N)=>beforeNamed.filter(o=>has(o.plus.id,N[0])&&has(o.minus.id,N[1])&&matches(o,N));
    const ordered=choose(names);
    const swapped=choose([names[1],names[0],names[2],names[3]]);
    const biased=choose(names.map(q=>[q[0],q[1],q[2]+1]));
    if(ordered.length!==1||swapped.length||biased.length)throw Error('ambiguous or non-discriminating earlier naming');
    const [o]=ordered, V=o.edge.v.map(id=>B.M.vertices.get(id).p);
    const normalPlus=o.plus.surface.n,normalMinus=o.minus.surface.n;
    if(Math.abs(dot(normalPlus,normalMinus))>1e-10)throw Error('nonperpendicular source walls');
    const sign=o.plus.sameSense?1:-1;
    const points=V.flatMap(v=>[add(v,scale(normalPlus,-Q.distance*Math.tan(Q.angle))),add(v,scale(normalMinus,sign*Q.distance))]);
    const afterHits=newFaces.flatMap(f=>{
     if(f.surface.type!=='plane'||f.loops.length!==1||f.loops[0].coedges.length!==4)return [];
     const ids=[...new Set([...edgeIds(f)].flatMap(e=>A.M.edges.get(e).v??[]))];
     if(ids.length!==4||ids.some(i=>!i))return [];
     const observed=ids.map(i=>A.M.vertices.get(i).p);
     const chosen=points.map(p=>observed.filter(q=>dist(p,q)<=T));
     if(chosen.some(q=>q.length!==1)||new Set(chosen.flat()).size!==4)return [];
     const maxMetres=Math.max(...points.map((p,j)=>dist(p,chosen[j][0])));
     const f64=points.filter((p,j)=>p.every((v,k)=>Object.is(v,chosen[j][0][k]))).length;
     const f32=points.filter((p,j)=>p.every((v,k)=>Object.is(Math.fround(v),Math.fround(chosen[j][0][k])))).length;
     return [{face:f.id,maxMetres,f64,f32}];
    });
    if(afterHits.length!==1)throw Error('source-named reconstruction did not select one new wall');
    const aEnd=touch(o.ends[0],names[2])&&touch(o.ends[1],names[3]);
    const bEnd=touch(o.ends[1],names[2])&&touch(o.ends[0],names[3]);
    if(!aEnd&&!bEnd)throw Error('broken end name continuity');
    desc.push({archive:row.named,edge:o.edge.id,nameStampKey:names,
               finFaces:[o.plus.id,o.minus.id],candidates:unordered.map(q=>q.edge.id),
               swapped:swapped.length,shiftedKey:biased.length,endpointOrder:[aEnd,bEnd],
               after:afterHits[0]});
   }
   if(desc.length!==20||new Set(desc.map(q=>q.edge)).size!==20||
      new Set(desc.map(q=>q.after.face)).size!==20||
      a.id!==3221||a.to!==3213||a.atom!==Q.atom||owner!==Q.priorFeature)
    throw Error('wrong earlier scope, edge count or final face count');
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,rows:desc});
  }
  rows.push({file:k,feature,stream,measuredRadius:r,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==1||rows.length!==1||rows[0].states.length!==1)throw Error('missing native body');
console.log(JSON.stringify(rows));
