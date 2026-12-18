'use strict';

// EXP-845. Verify earlier fillet edge names independently of the finished fillet.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const Q=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_fillet_face_names.py'),root,maps,'-']));
const K=Object.fromEntries(Q.map(q=>[q.file.slice(0,8),q]));
const control=new Map(JSON.parse(fs.readFileSync(p.join(__dirname,'../EXP839/checked-owned-native.json')))
 .map(q=>[q.file,q.states[0]]));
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
  const {stream,owner:feature}=K[k],n=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[stream].name;
  const S=P.streams(bytes);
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
   const attrs0=permanentFaces(B),shape=earlierEdges(B,attrs0);
   const has=(id,n)=>attrs0.get(id)?.some(q=>n[2]===q[1]&&n[3]===q[2]&&n[4]===q[4])??false;
   const touch=(ids,n)=>ids.some(id=>has(id,n));
   const named=K[k].rows.map(({row,names})=>{
    const un=shape.filter(v=>names.every(h=>touch(v.all,h)));
    const ordered=(N)=>[
     shape.filter(v=>has(v.plus.id,N[0])&&has(v.minus.id,N[1])&&N.every(h=>touch(v.all,h))),
     shape.filter(v=>has(v.plus.id,N[1])&&has(v.minus.id,N[0])&&N.every(h=>touch(v.all,h))),
    ];
    const [ord,rev]=ordered(names),[s0,s1]=ordered(names.map(q=>[q[0],q[1],q[2],q[3],q[4]+1]));
    const [t0,t1]=ordered(names.map(q=>[q[0],q[1],q[2],q[3]+1,q[4]]));
    const stampControl=[...new Set([...t0,...t1].map(v=>v.edge.id))];
    const ids=[...new Set([...ord,...rev].map(v=>v.edge.id))];
    const allowed=ids.length===1?[...ord,...rev].find(v=>v.edge.id===ids[0]):null;
    const end=allowed?[touch(allowed.ends[0],names[2])&&touch(allowed.ends[1],names[3]),
                      touch(allowed.ends[1],names[2])&&touch(allowed.ends[0],names[3])]:null;
    const direction=allowed?[ord.length>0&&end[0],rev.length>0&&end[1]]:null;
    if(allowed&&direction.filter(Boolean).length!==1)throw Error('unmatched or ambiguous complete name orientation');
    const available=allowed?null:names.map(n=>[...attrs0.keys()].filter(id=>has(id,n)).length);
    return {row,un:un.map(v=>v.edge.id),positive:ord.map(v=>v.edge.id),negative:rev.map(v=>v.edge.id),
            shifted:[...new Set([...s0,...s1].map(v=>v.edge.id))],stampControl,earlier:allowed?.edge.id??null,end,direction,available};
   });
   const D=control.get(k),expected=new Set(D.atRadius.flatMap(q=>q.positive?[q.positive.earlier]:q.bridge?[q.bridge.earlier]:[]));
   const matched=named.filter(q=>q.earlier!==null);
   if(expected.size!==matched.length||new Set(matched.map(q=>q.earlier)).size!==matched.length||
      matched.some(q=>!expected.has(q.earlier))||named.some(q=>q.stampControl.length)||
      a.id!==D.now||a.to!==D.to||a.atom!==D.atom||owner!==D.priorFeature)
    throw Error(JSON.stringify({file:k,expected:[...expected],got:matched.map(q=>q.earlier),shifted:named.filter(q=>q.shifted.length),state:[a.id,a.to,a.atom,owner]}));
   out.push({now:a.id,to:a.to,body:a.body,atom:a.atom,priorAtom:X.a.get(a.body),priorFeature:owner,
             faces:A.faces.length,before:B.faces.length,named});
  }
  if(out.length!==1)throw Error('missing exact earlier state');
  rows.push({file:k,feature,stream,states:out});
 }
}
function normAxis(v,a){return Math.hypot(v[1]*a[2]-v[2]*a[1],v[2]*a[0]-v[0]*a[2],v[0]*a[1]-v[1]*a[0]);}
if(seen.size!==4||rows.length!==4)throw Error('missing native body');
console.log(JSON.stringify(rows));
