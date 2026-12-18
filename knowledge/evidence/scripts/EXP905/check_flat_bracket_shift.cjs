'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const [root,maps,reader]=process.argv.slice(2,5).map(x=>p.resolve(x));
const shift=Number(process.argv[5]||0);
const factor=Number(process.env.FLAT_FACTOR??0.5);
assert(factor>=0&&factor<=1);
const A=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'../EXP859/read_flat_box_rectangles.py'),root,maps]));
const row=A.rows.find(q=>q.file.startsWith('636b653d'));
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {edgePath}=require(reader+'/src/brep/volume'),{delta}=require('../EXP659/delta_with_forks.cjs');
const G=require(reader+'/src/geom/eval'),{sub,dot,dist,cross}=G,T=1e-9;
const thickness=.0012192,states=new Set(['final:0',649,650,657]);
const rec=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
 if(file!==row.file)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 const native=S[map.streams[row.stream].name.replace(/-ResolvedFeatures$/,'-Partition')],blocks=P.sections(native,0).out;
 function visit(state,part){
  if(!states.has(state))return;
  assert(!part.error&&topology(part).errors.length===0);
  const U=build(part);
  const ids=U.faces.some(f=>f.id===280)?[280,289]:[137,141];
  const [A,B]=ids.map(i=>U.faces.find(f=>f.id===i)?.surface);
  assert(A?.type==='plane'&&B?.type==='plane'&&Math.abs(dot(A.n,B.n))>1-1e-12);
  const thickness=Math.abs(dot(sub(A.p,B.p),A.n));
  assert(Math.abs(thickness-.0012192)<=T);
  const displaced=p=>p[1]<0?[p[0],p[1]+shift,p[2]]:p;
  const vertices=new Map([...U.vertices].map(([i,v])=>[i,{...v,p:displaced(v.p)}]));
  const lower=e=>e.v?.length===2&&e.v.every(i=>U.vertices.get(i)?.p[1]<0);
  const adjusted=c=>c?.type==='circle'?{...c,c:[c.c[0],c.c[1]+shift,c.c[2]]}:
     c?.type==='trimmed'?{...c,basis:adjusted(c.basis)}:c;
  const edges=new Map([...U.edges].map(([i,e])=>[i,lower(e)?{...e,curve:adjusted(e.curve)}:e]));
  const M={...U,vertices,edges},put=id=>M.vertices.get(id).p;
  for(const q of row.boxes){
   const u=q.matrix.slice(0,3),v=q.matrix.slice(3,6),n=cross(u,v);
   const E=new Map(),inc=new Map(),C=new Map();
   for(const e of M.edges.values()){
    let c=e.curve;while(c?.type==='trimmed')c=c.basis;
    if(c?.type==='circle'){
     if(Math.abs(dot(c.n,u))>1-1e-12&&e.v?.length===2&&e.v.every(id=>M.vertices.has(id)))C.set(e.id,c);
    }
   }
   function add(e,L,raw,tangent){
    E.set(e.id,{id:e.id,ends:e.v,flatLength:L,rawLength:raw,tangent});
    for(const i of e.v){
     const K=inc.get(i)??[];K.push(e.id);inc.set(i,K);
    }
   }
   for(const e of M.edges.values()){
    if(e.v?.length!==2||!e.v.every(i=>M.vertices.has(i)))continue;
    const [a,b]=e.v.map(put);
    if(Math.abs(dot(sub(a,b),u))>T)continue;
    let c=e.curve;while(c?.type==='trimmed')c=c.basis;
    if(c?.type==='line'){
     const d=sub(b,a),L=Math.hypot(...d);
     if(L>1e-7)add(e,L,L,()=>d.map(x=>x/L));
    }else if(C.has(e.id)){
     const mate=[...C].filter(([id,k])=>id!==e.id&&Math.abs(Math.abs(c.r-k.r)-thickness)<=T&&
       Math.abs(dot(c.n,k.n))>1-1e-12&&Math.hypot(...cross(sub(c.c,k.c),c.n))<=T);
     if(!mate.length)continue;
     const candidates=new Set(mate.map(([,k])=>factor===0.5?(c.r+k.r)/2:Math.min(c.r,k.r)+factor*Math.abs(c.r-k.r)));
     if(candidates.size!==1)continue;
     const R=[...candidates][0],j=edgePath(e,M.vertices);
     if(!j)continue;
     const t=Math.abs(j.t1-j.t0);
     if(!(t>1e-5&&t<=Math.PI+1e-12))continue;
     add(e,R*t,c.r*t,i=>cross(c.n,sub(put(i),c.c)).map(x=>x/c.r));
    }
   }
   const observed=[];
   function ends(id,initial,seen,path,sum,rawL){
    if(path.length===6)return;
    const last=path.at(-1),previous=E.get(last),tos=[];
    for(const k of inc.get(id)??[]){
     if(seen.has(k))continue;
     const next=E.get(k),x=previous.tangent(id),y=next.tangent(id);
     if(Math.abs(dot(x,y))<1-1e-10)continue;
     tos.push(k);
    }
    if(!tos.length){
     observed.push({path,sum,rawL,anchor:initial,terminal:id});return;
    }
    for(const k of tos){
     const next=E.get(k),j=next.ends.find(v=>v!==id);
     ends(j,initial,new Set([...seen,k]),[...path,k],sum+next.flatLength,rawL+next.rawLength);
    }
   }
   for(const e of E.values()){
    if(!e.ends.every(i=>Math.abs(dot(sub(put(i),put(e.ends[0])),n))<=T)||
       Math.abs(dot(e.tangent(e.ends[0]),v))<1-1e-12)continue;
    for(const [i,j]of [e.ends,[...e.ends].reverse()])
     ends(j,i,new Set([e.id]),[e.id],e.flatLength,e.rawLength);
   }
   const tests=observed.map(s=>{
    const y=dot(v,put(s.anchor))+q.base[1];
    return {path:s.path,minus:Math.abs(y-s.sum-q.extent[1][0]),signedResidual:y-s.sum-q.extent[1][0],plus:Math.abs(y+s.sum-q.extent[1][1]),
      signedWithOuterControl:Math.abs(y-s.rawL-q.extent[1][0])};
   });
   tests.sort((a,b)=>a.minus-b.minus);
   const xs=[...M.vertices.values()].map(o=>dot(u,o.p)+q.base[0]);
   const transverse=Math.max(Math.abs(Math.min(...xs)-q.extent[0][0]),
      Math.abs(Math.max(...xs)-q.extent[0][1]));
   const right=Math.min(...tests.map(t=>t.plus));
   const matches=tests.filter(x=>x.minus<=T);
   rec.push({state,box:q.a,shiftApplied:shift!==0,longitudinalMatchesWorldY:Math.abs(v[1])>1-1e-12,completePaths:observed.length,minErrorMetres:tests[0]?.minus??null,transverseErrorMetres:transverse,
    rightErrorMetres:right,allFourMatch:matches.length>0&&transverse<=T&&right<=T,
    negMatches:tests.filter(x=>x.minus<=T).length,posMatches:tests.filter(x=>x.plus<=T).length,
    nearestIds:tests[0]?.path??[],nearestSignedMetres:tests[0]?.signedResidual??null,nearestUncorrectedErrorMetres:tests[0]?.signedWithOuterControl??null});
  }
 }
 for(const [i,s]of blocks.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),q=X.parse(bytes,true);visit('final:'+i,q);
  if(blocks[i+1]?.kind==='deltas'){
   const d=delta(Buffer.from(blocks[i+1].body),{bytes,parsed:q},X,(g,live)=>visit(g.id,{...q,nodes:[...live.values()]}));
   assert(!d.error&&!Object.keys(d.mismatch??{}).length);
  }
 }
 break;
}
assert.equal(rec.length,16);
if(factor===0.5)assert.equal(rec.filter(x=>x.allFourMatch).length,shift===.002794?10:0);
console.log(JSON.stringify(rec,null,2));
