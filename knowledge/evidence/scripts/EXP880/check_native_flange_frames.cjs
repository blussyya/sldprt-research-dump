'use strict';

// Test the flange in adjacent native states without reading a display mesh.

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(k=>p.resolve(k));
const archive=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_flange_frames.py'),root,maps],{env:{...process.env,NATIVE:'1'}}));
const targets=new Map(archive.map(q=>[q.file,q]));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const G=require(p.join(reader,'src/geom/eval')),{build}=require(p.join(reader,'src/brep/native'));
const {topology}=require(p.join(reader,'src/parasolid/topology'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {dot,dist,mul,add,sub,norm}=G,T=1e-9;
const results=[];
const outnormal=f=>mul(f.surface.n,f.sameSense?1:-1);

function collect(X){
 const checks=topology(X);
 assert(checks.errors.every(e=>/^NURBS 1823: (?:control size|knot sizes)$/.test(e)));

 const M=build(X),N=new Map(X.nodes.map(n=>[n.index,n])),attrs=new Map();
 for(const n of X.nodes.filter(v=>v.type===81)){
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(tag))continue;
  const q=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(q.length!==1)continue;
  if(!attrs.has(n.values.owner))attrs.set(n.values.owner,{});
  attrs.get(n.values.owner)[tag]=q[0];
 }
 const edgeFaces=new Map();
 for(const f of M.faces)for(const l of f.loops)for(const c of l.coedges){
  if(!edgeFaces.has(c.edge))edgeFaces.set(c.edge,new Map());
  edgeFaces.get(c.edge).set(f.id,f);
 }
 return {M,attrs,edgeFaces,issues:checks.errors};
}
function cylinders(stock,body,axis,centre,inner,outer){
 const out=[];
 for(const f of stock.M.faces){
  const s=f.surface;
  if(f.body!==body||s.type!=='cylinder'||Math.abs(Math.abs(dot(s.a,axis))-1)>1e-12)continue;
  if(Math.min(Math.abs(s.r-inner),Math.abs(s.r-outer))>T)continue;
  const dq=sub(s.p,centre),off=norm(sub(dq,mul(axis,dot(dq,axis))));
  if(off>T)continue;
  const v=new Set(f.loops.flatMap(l=>l.coedges.flatMap(c=>stock.M.edges.get(c.edge).v??[])).filter(k=>stock.M.vertices.has(k)));
  const t=[...v].map(k=>dot(sub(stock.M.vertices.get(k).p,centre),axis));
  out.push([f.id,s.r,off,v.size,t.length?Math.min(...t):null,t.length?Math.max(...t):null]);
 }
 return out.sort((a,b)=>a[1]-b[1]);
}

function plateEdge(old,body,C,U,V){
 const {M,edgeFaces}=old;
 const lines=[];
 for(const [id,e] of M.edges){
  if(e.curve.type!=='line'||!e.v||e.v.some(k=>!M.vertices.has(k)))continue;
  const faces=[...(edgeFaces.get(id)?.values()??[])];
  if(faces.length!==2||faces.some(f=>f.body!==body||f.surface.type!=='plane'))continue;
  const endpoints=e.v.map(k=>M.vertices.get(k).p);
  lines.push({id,faces,endpoints,mid:mul(add(...endpoints),.5),length:dist(...endpoints)});
 }
 const face=(e,w)=>e.faces.find(f=>dist(outnormal(f),w)<1e-12);
 const find=p=>lines.filter(e=>dist(e.mid,p)<T&&face(e,U)&&face(e,V));
 const [oldEdge]=find(C);assert.equal(find(C).length,1);
 assert.equal(find(add(C,mul(U,1e-6))).length,0);
 assert.equal(find(add(C,mul(V,1e-6))).length,0);
 const pairs=[];
 for(const [n,s] of [[U,V],[V,U]])for(const e of lines){
  if(!face(e,mul(n,-1))||face(e,s)?.id!==face(oldEdge,s).id||
     Math.abs(e.length-oldEdge.length)>T)continue;
  const v=sub(C,e.mid),t=dot(v,n);
  if(t>0&&t<.01&&dist(v,mul(n,t))<T)pairs.push({e,n,s,t});
 }
 assert.equal(pairs.length,1);
 const [{e,n,s,t}]=pairs;
 const ends=oldEdge.endpoints;
 return {oldEdge,opposite:e,n,s,t,axis:G.unit(sub(ends[1],ends[0])),
         thicknessFaces:[face(oldEdge,n).id,face(e,mul(n,-1)).id],
         sideFace:face(oldEdge,s).id};
}

function scopedIssues(stock,analytic,checkTrims){
 if(!stock.issues.length)return [];
 const bad=stock.issues.map(s=>s.replace('NURBS ','').split(':')[0]);
 assert(bad.every(k=>k==='1823'));
 for(const id of analytic){
  const f=stock.M.faces.find(F=>F.id===id);
  assert(f&&['plane','cylinder'].includes(f.surface.type));
  if(checkTrims)for(const l of f.loops)for(const coedge of l.coedges)
   assert(['line','circle','ellipse'].includes(stock.M.edges.get(coedge.edge).curve.type));
 }
 return stock.issues;
}

function compare(q,later,before){
 const [U,V,A,B,C]=q.xyz,r=q.radius;
 const {id:aState,s:J}=before,{id:bState,s:K}=later;
 const [[a,aa],...others]=[...J.attrs].filter(([,e])=>e.ATOM_ID_2001===q.earlierAtom);
 const [[b,bb],...laterOthers]=[...K.attrs].filter(([,e])=>e.LAST_BODY_MODIFYING_FEATURE_ID===q.owner);
 assert.equal(others.length+laterOthers.length,0);
 const {oldEdge,opposite,n,s,t,axis,thicknessFaces,sideFace}=plateEdge(J,a,C,U,V);
 const R=r+t,c=add(C,mul(n,r));
 const newCylinders=cylinders(K,b,axis,c,r,R);
 assert.equal(newCylinders.length,2);
 assert(newCylinders.every(([i,v],j)=>Math.abs(v-[r,R][j])<T));
 const offsets=(stock,body,u,v)=>cylinders(stock,body,axis,add(add(C,mul(U,u)),mul(V,v)),r,R).length;
 const miss=[cylinders(J,a,axis,c,r,R).length,
             cylinders(K,b,axis,add(C,mul(n,-r)),r,R).length,
             cylinders(K,b,axis,add(C,mul(s,r)),r,R).length,
             offsets(K,b,-R,-R),offsets(K,b,-R,r)];
 assert.deepEqual(miss,[0,0,0,0,0]);
 const oldFaces=[...thicknessFaces,sideFace];
 const oldBounds=[];
 for(const [w,P] of [[V,A],[U,B]]){
  const inset=dot(sub(C,P),w);
  assert(inset>0&&dist(add(C,mul(w,-inset)),P)<T);
  const q10=inset*10,faces=[];
  for(const f of J.M.faces){
   if(f.body!==a||f.surface.type!=='plane'||dist(outnormal(f),mul(w,-1))>1e-12)continue;
   const d=dot(sub(C,f.surface.p),w);
   if(Math.abs(q10-d)<T)faces.push([f.id,d,Math.abs(q10-d)]);
  }
  const oldAxes=[];
  if(w===s&&!faces.length){
   const cOld=add(c,mul(s,-q10));
   for(const [i,v,d] of cylinders(J,a,axis,cOld,r,R))oldAxes.push([i,v,d]);
  }
  assert(faces.length===1||oldAxes.length===2);
  const control=add(C,mul(w,-inset+1e-6));
  assert(dist(P,control)>T);
  oldBounds.push({inset,faces,oldAxes,preScale:q10});
 }
 assert(dist(C,oldEdge.mid)<T);
 const clips=newCylinders.map(([f,v,e,n1,lo,hi])=>{
  const al=oldEdge.endpoints.map(u=>dot(sub(u,c),axis)).sort((a,b)=>a-b);
  assert(n1===4);
  return {face:f,radius:v,axisError:e,trimVertices:n1,axialInsets:[lo-al[0],al[1]-hi]};
 });
 return {file:q.file,stream:q.stream,frame:q.start,classAt:q.classAt,radiusAt:q.radiusAt,
         owner:q.owner,child:q.child,secondAtom:q.secondAtom,
         earlier:{state:aState,body:a,atom:aa.ATOM_ID_2001,owner:aa.LAST_BODY_MODIFYING_FEATURE_ID},
         later:{state:bState,body:b,atom:bb.ATOM_ID_2001,owner:bb.LAST_BODY_MODIFYING_FEATURE_ID},
         sideFace,thicknessFaces,oldEdge:oldEdge.id,oppositeEdge:opposite.id,thickness:t,
         edgeLength:oldEdge.length,midpointError:dist(C,oldEdge.mid),
         axisBasis:n===U?'U':'V',signedAxisOffset:r,oldBounds,clips,controls:miss,
         issues:{earlier:scopedIssues(J,oldFaces,false),later:scopedIssues(K,clips.map(v=>v.face),true)}};
}

function attrs(X,k,v){
 const N=new Map(X.nodes.map(n=>[n.index,n]));
 return X.nodes.some(n=>n.type===81&&
 N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string===k&&
 n.values.fields.some(i=>N.get(i)?.type===82&&Array.from(N.get(i).values.values)[0]===v));
}
for(const folder of ['test files original','test files new','test files online']){
 const d=p.join(root,folder);
 for(const f of fs.readdirSync(d,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(d,f)),h=createHash('sha256').update(raw).digest('hex'),q=targets.get(h);
  if(!q)continue;
  targets.delete(h);
  const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  const key=m.streams[q.stream].name.replace(/-ResolvedFeatures$/,'-Partition');
  const sections=P.sections(P.streams(raw)[key],0).out;
  let compared=0;
  for(const [j,s] of sections.entries()){
   if(s.kind!=='partition'||sections[j+1]?.kind!=='deltas')continue;
   const bytes=Buffer.from(s.body),parsed=XT.parse(bytes,true),states=new Map();
   assert(!parsed.error);
   const record=(id,g,X)=>{
    if(attrs(X,'LAST_BODY_MODIFYING_FEATURE_ID',q.owner)||attrs(X,'ATOM_ID_2001',q.earlierAtom))
      states.set(id,{id,g,s:collect(X)});
   };
   record('final',null,parsed);
   const d=delta(Buffer.from(sections[j+1].body),{bytes,parsed},XT,(g,live)=>{
    record(g.id,g,{...parsed,nodes:[...live.values()]});
   });
   assert(!d.error&&!Object.keys(d.mismatch??{}).length,d.error);
   for(const state of states.values()){
    if(![...state.s.attrs.values()].some(a=>a.LAST_BODY_MODIFYING_FEATURE_ID===q.owner))continue;
    const prior=states.get(state.g?.to??d.first);
    assert(prior);results.push(compare(q,state,prior));compared++;
   }
  }
  assert.equal(compared,1);
 }
}
assert.equal(targets.size,0);
console.log(JSON.stringify(results.sort((a,b)=>a.file.localeCompare(b.file)),null,2));
