'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC]=process.argv.slice(2).map(x=>p.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const B=require(R+'/src/brep/native');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const W=new Map(),rows=[],tol=1e-9;
for(const q of JSON.parse(fs.readFileSync(SC)).rows){
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push(q);
}
const sha=b=>createHash('sha256').update(b).digest('hex');
const tuple=(b,p)=>[0,8,16].map(d=>b.readDoubleLE(p+d));
const txt=v=>Array.isArray(v)?v.join(''):v;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const bits=(a,b)=>a.every((v,i)=>Object.is(v,b[i]));
function view(nodes,parsed){
 let model;
 try{model=B.build({...parsed,nodes});}catch{return null;}
 const N=new Map(nodes.map(n=>[n.index,n])),last=new Map(),nativeFaces=new Map();
 for(const t of nodes){
  if(t.name==='FACE'){
   const shell=N.get(t.values.shell)??N.get(t.values.front_shell);
   if(shell?.values.body&&t.values.node_id!=null){
    if(!nativeFaces.has(t.values.node_id))nativeFaces.set(t.values.node_id,new Set());
    nativeFaces.get(t.values.node_id).add(shell.values.body);
   }
  }
  if(t.type!==81)continue;
  const flag=txt(N.get(N.get(t.values.definition)?.values.identifier)?.values.string);
  if(flag!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const data=t.values.fields.flatMap(k=>N.get(k)?.type===82?Array.from(N.get(k).values.values):[]);
  if(data.length===1&&N.get(t.values.owner)?.name==='BODY'){
   if(!last.has(t.values.owner))last.set(t.values.owner,new Set());
   last.get(t.values.owner).add(data[0]);
  }
 }
 const edgeBodies=new Map();
 for(const f of model.faces){
  const B=nativeFaces.get(f.displayId);
  if(!B||B.size!==1)continue;
  const k=[...B][0];
  for(const l of f.loops)for(const a of l.coedges??[]){
   if(!edgeBodies.has(a.edge))edgeBodies.set(a.edge,new Set());
   edgeBodies.get(a.edge).add(k);
  }
 }
 const lines=[];
 for(const e of model.edges.values()){
  if(e.v?.length!==2||e.v[0]===e.v[1])continue;
  let g=e.curve;
  while(g?.type==='trimmed')g=g.basis;
  if(g?.type!=='line')continue;
  const points=e.v.map(id=>model.vertices.get(id)?.p);
  if(points.some(t=>!t)||!edgeBodies.has(e.id)||edgeBodies.get(e.id).size!==1)continue;
  const body=[...edgeBodies.get(e.id)][0];
  const edge=nodes.filter(x=>x.name==='EDGE'&&x.values.node_id===e.displayId&&x.values.owner===body);
  if(edge.length!==1)continue;
  const feature=last.get(body);
  lines.push({edge:e.id,vertices:e.v,body,owner:feature?.size===1?[...feature][0]:null,points});
 }
 return lines;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw);
 if(!W.has(h))continue;
 const pending=W.get(h),A=L.archive(raw);W.delete(h);
 const compared=new Set();
 const binary=A.ole?O.read(raw):null;
 const entries=binary?binary.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const slot=e=>[e.name,e.start??e.dataStart,e.size,e.compSize??null].join('|');
 const ids=new Map();
 entries.forEach((e,i)=>{const k=slot(e);if(!ids.has(k))ids.set(k,[]);ids.get(k).push(i);});
 for(const [n,E]of A.by){
  const match=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
  if(!match)continue;
  const b=A.ole?Buffer.from(binary.stream(E)):z.inflateRawSync(raw.subarray(E.dataStart,E.dataStart+E.compSize),{maxOutputLength:E.size});
  if(!A.ole){assert.equal(b.length,E.size);assert.equal(Z.crc32(b),E.crc);}
  const hash=sha(b),cfg=Number(match[1]),batch=pending.filter(q=>q.rfSHA256===hash&&ids.get(slot(E))?.length===1&&ids.get(slot(E))[0]===q.stream);
  if(!batch.length)continue;
  for(const q of batch){assert(!compared.has(q));compared.add(q);}
  const sec=A.exact('Config-'+cfg+'-Partition')??(cfg===0?A.exact('Partition'):null);
  if(!sec){for(const q of batch)rows.push({...q,config:cfg,reason:'missing partition'});continue;}
  const r=P.sections(A.read(sec),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
  if(r.error){for(const q of batch)rows.push({...q,config:cfg,reason:'partition sections refused'});continue;}
  const all=[],fail=[];
  for(const [i,s] of r.out.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),base=X.parse(bytes,true);
   if(base.error||!base.terminated||base.consumed!==base.total){fail.push([i,'parse']);continue;}
   const temporary=[['base',base.nodes]];
   if(r.out[i+1]?.kind==='deltas'){
    const D=delta(Buffer.from(r.out[i+1].body),{bytes,parsed:base},X,(g,N)=>temporary.push([g.id,[...N.values()]]));
    if(D.error||Object.keys(D.mismatch??{}).length){fail.push([i,'replay']);continue;}
   }
   for(const [j,nodes]of temporary){
    const lines=view(nodes,base);
    if(lines)all.push([i,j,lines]);else fail.push([i,j,'topology']);
   }
  }
  for(const q of batch){
   const saved=d=>[tuple(b,q.at+d),tuple(b,q.at+24+d)];
   const base=saved(0),shifts=[-4,-2,2,4].map(saved);
   function test(A,B){
    if(!A.flat().every(Number.isFinite))return [Infinity,false,false];
    const same=Math.max(dist(A[0],B[0]),dist(A[1],B[1]));
    const reverse=Math.max(dist(A[0],B[1]),dist(A[1],B[0]));
    const opposite=reverse<same,v=opposite?[B[1],B[0]]:B;
    return [Math.min(same,reverse),bits(A[0],v[0])&&bits(A[1],v[1]),opposite];
   }
   let sameOwner=0,shiftedOwner=0,shiftedOther=0;
   const hits=[],other=[];
   for(const [i,j,L]of all)for(const e of L){
    const own=e.owner===q.owner;
    sameOwner+=Number(own);
    const shift=shifts.filter(t=>test(t,e.points)[0]<=tol).length;
    if(own)shiftedOwner+=shift;else shiftedOther+=shift;
    const [res,bits,reverse]=test(base,e.points);
    if(res>tol)continue;
    const row={section:i,state:j,edge:e.edge,vertices:e.vertices,body:e.body,lastModifyingFeature:e.owner,
               residualMetres:res,bitExact:bits,reversed:reverse};
    (own?hits:other).push(row);
   }
   rows.push({...q,config:cfg,states:all.length,fail,sameOwnerEdgesCompared:sameOwner,
              shiftedOwnerMatches:shiftedOwner,shiftedOtherMatches:shiftedOther,matched:hits,otherOwner:other});
  }
 }
 for(const q of pending)if(!compared.has(q))rows.push({...q,reason:'exact RF archive not found'});
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)));
