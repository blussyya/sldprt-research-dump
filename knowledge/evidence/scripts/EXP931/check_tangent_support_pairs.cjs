'use strict';

// EXP-931. Compare earlier support feet and native trims without assuming a right-angle section.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [root,maps,reader,rows]=process.argv.slice(2).map(v=>p.resolve(v));
const all=JSON.parse(fs.readFileSync(rows));
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt'));
const {build}=require(p.join(reader,'src/brep/native')),{topology}=require(p.join(reader,'src/parasolid/topology'));
const {edgePath}=require(p.join(reader,'src/brep/volume'));
const G=require(p.join(reader,'src/geom/eval')),{delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;

function attributes(parsed){
 const N=new Map(parsed.nodes.map(n=>[n.index,n])),bodies=new Map();
 for(const n of N.values()){
  if(n.type!==81||N.get(n.values.owner)?.name!=='BODY')continue;
  const key=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID'].includes(key))continue;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(v.length!==1)continue;
  if(!bodies.has(n.values.owner))bodies.set(n.values.owner,{});
  bodies.get(n.values.owner)[key]=v[0];
 }
 return bodies;
}

function scope(S,b){
 const F=S.faces.filter(f=>f.body===b),refs=new Map();
 for(const f of F)for(const q of f.loops)for(const c of q.coedges){
  if(!refs.has(c.edge))refs.set(c.edge,[]);
  refs.get(c.edge).push(f);
 }
 const E=[...refs.keys()].map(q=>S.edges.get(q)),V=new Map();
 for(const e of E)for(const x of e.v??[]){
  if(x)V.set(x,S.vertices.get(x).p);
 }
 return {E,V,refs,model:S};
}

function predict(q,B,A){
 const r=q.radius,C=q.centre;
 if(r===0)return {name:q.name,zero:true};
 const K=new Map(),faces=new Map();
 for(const S of B.refs.values())for(const f of S)faces.set(f.id,f);
 for(const [i,f]of faces){
  if(!['plane','cylinder','cone','torus','sphere'].includes(f.surface.type))continue;
  const v=G.surfaceDistance(f.surface,C);
  if(!v.n||Math.abs(Math.abs(v.d)-r)>T)continue;
  const p=G.sub(C,G.mul(v.n,v.d));
  const after=[...A.V].filter(([k,q])=>G.dist(p,q)<=T);
  K.set(i,{p,d:v.d,n:v.n,type:f.surface.type,vertices:after.map(q=>q[0])});
 }
 const candidates=[];
 for(const e of B.E){
  const m=B.refs.get(e.id);
  if(m.length!==2||m.some(f=>!K.has(f.id)))continue;
  const [x,y]=m.map(f=>K.get(f.id)),P=x.p,Q=y.p;
  if(G.dist(P,Q)<=T)continue;
  const result=A.E.filter(e=>e.v?.every(Boolean)&&
           [[x,y],[y,x]].some(([a,b])=>a.vertices.includes(e.v[0])&&b.vertices.includes(e.v[1])));
  const [n,w]=[x,y].map(z=>z.n);
  const angle=Math.acos(Math.min(1,Math.max(-1,G.dot(G.mul(n,Math.sign(x.d)),G.mul(w,Math.sign(y.d))))));
  const U=G.unit(G.sub(P,C)),V=G.unit(G.sub(Q,C)),dot=G.dot(U,V),N=G.unit(G.sub(V,G.mul(U,dot))),Z=G.cross(U,N);
  const tested=result.map(edge=>{
   let q=edge.curve;while(q.type==='trimmed')q=q.basis;
   const L=q.type==='intersection'?q.chart.map(h=>h.slice(0,3)):null;
   const S=L??(()=>{const a=edgePath(edge,A.model.vertices);return Array.from({length:9},(_,i)=>G.curvePoint(a.c,a.t0+(a.t1-a.t0)*i/8));})();
   const ang=[],pos=[],plan=[];
   for(const h of S){
    const d=G.sub(h,C),theta=Math.atan2(G.dot(d,N),G.dot(d,U));ang.push(theta);
    const pred=G.add(C,G.mul(G.add(G.mul(U,Math.cos(theta)),G.mul(N,Math.sin(theta))),r));
    pos.push(G.dist(h,pred));plan.push(Math.abs(G.dot(d,Z)));
   }
   const types=q.type==='intersection'?q.surfaces.map(s=>s.type):null;
   const targetPlane=q.type==='intersection'?q.surfaces.find(s=>s.type==='plane'):null;
   const chartPlane=targetPlane?Math.max(...S.map(h=>Math.abs(G.dot(G.sub(h,targetPlane.p),targetPlane.n)))):null;
   const axes=G.unit(G.cross(x.n,y.n));
   const axialSlide=Math.max(...S.map(h=>Math.abs(G.dot(G.sub(h,C),axes))));
   return {edge:edge.id,type:q.type,supportTypes:types,samples:S.length,world:Math.max(...pos),plane:Math.max(...plan),
           fromZero:Math.abs(Math.min(...ang)),fromEnd:Math.abs(Math.max(...ang)-angle),chartPlane,axialSlide};
  });
  candidates.push({oldEdge:e.id,oldFaces:m.map(f=>f.id),mode:[x.type,y.type],feet:[x.vertices,y.vertices],footError:[x,y].map(q=>q.vertices.map(v=>G.dist(q.p,A.V.get(v)))),
        result:result.map(e=>[e.id,e.curve.type]),angle,tested});
 }
 return {name:q.name,planeFaces:K.size,candidates};
}

function measure(raw,R,name){
 const pack=raw[name.replace(/-ResolvedFeatures$/,'-Partition')];
 if(!pack)return {withoutPartition:true,states:[]};
 const out=P.sections(pack,0).out,W=new Map(),targets=[];
 function visit(V,id,to,section){
  const a=attributes(V),own=[...a].filter(([,q])=>q.LAST_BODY_MODIFYING_FEATURE_ID===R.feature&&
    (R.firstLiteralAtom===null||q.ATOM_ID_2001===R.firstLiteralAtom));
  const x={V,id,to,section,a};
  W.set(section+':'+id,x);
  for(const [b,v]of own)targets.push({frame:x,body:b,atom:v.ATOM_ID_2001});
 }
 for(const [i,s]of out.entries()){
  if(s.kind!=='partition')continue;
  const b=Buffer.from(s.body),base=XT.parse(b,true);
  if(base.error)return {decodeError:true,states:[]};
  visit(base,'final',null,i);
  if(out[i+1]?.kind!=='deltas')continue;
  const d=delta(Buffer.from(out[i+1].body),{bytes:b,parsed:base},XT,(g,V)=>{
   if(g.prev===0&&g.header[4]===0)W.get(i+':final').to=g.id;
   visit({...base,nodes:[...V.values()]},g.id,g.to,i);
  });
  if(d.error||Object.keys(d.mismatch??{}).length)return {replayError:true,states:[]};
 }
 const M=new Map(),states=[];
 function memo(F){
  if(!M.has(F)){
   const errors=topology(F.V).errors;
   if(errors.length)throw Error('native topology check failed');
   M.set(F,build(F.V));
  }
  return M.get(F);
 }
 for(const {frame:S,body,atom}of targets){
  const prior=W.get(S.section+':'+S.to),before=[...prior?.a??[]].filter(([,q])=>q.ATOM_ID_2001===atom&&
                         q.LAST_BODY_MODIFYING_FEATURE_ID!==R.feature);
  if(before.length!==1){
   states.push({state:S.id,prior:S.to,atom,withoutOwnerBefore:true});
   continue;
  }
  try{
   const B=scope(memo(prior),before[0][0]),A=scope(memo(S),body);
   states.push({state:S.id,prior:S.to,atom,rows:R.sections.map(q=>predict(q,B,A))});
  }catch(e){states.push({state:S.id,prior:S.to,atom,geometryError:true});}
 }
 return {states};
}

const want=new Map();
for(const q of all.records){
 if(!want.has(q.file))want.set(q.file,[]);
 want.get(q.file).push(q);
}
const found=[];
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const rel of fs.readdirSync(path,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(path,rel)),h=createHash('sha256').update(bytes).digest('hex');
  const Q=want.get(h);
  if(!Q)continue;
  want.delete(h);
  const streams=P.streams(bytes),index=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const R of Q)found.push({file:h,save:R.save,stream:R.stream,feature:R.feature,positive:R.sections.filter(q=>q.radius>0).length,
                       distinctPositive:new Set(R.sections.filter(q=>q.radius>0).map(q=>q.radius)).size,
                       counted:[R.edgeListWithCount[1],R.vertexListWithCount[1]],...measure(streams,R,index.streams[R.stream].name)});
 }
}
assert.equal(want.size,0);
console.log(JSON.stringify(found.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.feature-b.feature),null,2));
