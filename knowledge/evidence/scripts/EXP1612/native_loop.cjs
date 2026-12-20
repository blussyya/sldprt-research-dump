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
const txt=v=>Array.isArray(v)?v.join(''):v;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const unit=x=>x.map(v=>v/Math.hypot(...x));
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function view(nodes,parsed){
 let model;
 try{model=B.build({...parsed,nodes});}catch{return null;}
 const N=new Map(nodes.map(n=>[n.index,n])),last=new Map(),attrs=new Map();
 for(const t of nodes){
  if(t.type!==81)continue;
  const flag=txt(N.get(N.get(t.values.definition)?.values.identifier)?.values.string);
  if(flag==='LAST_BODY_MODIFYING_FEATURE_ID'){
   const data=t.values.fields.flatMap(k=>N.get(k)?.type===82?Array.from(N.get(k).values.values):[]);
   if(data.length===1&&N.get(t.values.owner)?.name==='BODY')last.set(t.values.owner,data[0]);
  }else if(flag==='FACE_ID_2001'){
   const f=N.get(t.values.owner);
   const w=Array.from(N.get(t.values.fields?.[2])?.values?.values??[]);
   const body=(N.get(f?.values.shell)??N.get(f?.values.front_shell))?.values.body;
   if(f?.name==='FACE'&&w.length>=3){
    const key=JSON.stringify([body,f.values.node_id]);
    if(!attrs.has(key))attrs.set(key,[]);
    attrs.get(key).push(w);
   }
  }
 }
 const E=new Map();
 for(const f of model.faces)for(const l of f.loops)for(const a of l.coedges??[]){
  if(!E.has(a.edge))E.set(a.edge,{bodies:new Set(),faces:[]});
  const hit=E.get(a.edge);
  hit.bodies.add(f.body);
  hit.faces.push(...(attrs.get(JSON.stringify([f.body,f.displayId]))??[]));
 }
 const out=[];
 for(const e of model.edges.values()){
  if(!E.has(e.id)||E.get(e.id).bodies.size!==1)continue;
  let s=e.curve;
  while(s?.type==='trimmed')s=s.basis;
  if(s?.type!=='circle'||!e.v||s.r<=0)continue;
  const A=E.get(e.id),body=[...A.bodies][0],owner=last.get(body)??null;
  const V=e.v.map(id=>model.vertices.get(id)?.p);
  if(V.some(t=>!t))continue;
  out.push({id:e.id,body,owner,axis:unit(s.n),centre:s.c,r:s.r,vertices:e.v,
            faces:A.faces,curveAt:true});
 }
 return out;
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw);
 if(!W.has(h))continue;
 const pending=W.get(h),A=L.archive(raw);W.delete(h);
 const compared=new Set();
 const directory=A.ole?O.read(raw).entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const index=new Map(directory.map((entry,i)=>[entry.name,i]));
 for(const [n,E]of A.by){
  const match=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
  if(!match)continue;
  const b=A.ole?Buffer.from(O.read(raw).stream(E)):z.inflateRawSync(raw.subarray(E.dataStart,E.dataStart+E.compSize),{maxOutputLength:E.size});
  if(!A.ole){assert.equal(b.length,E.size);assert.equal(Z.crc32(b),E.crc);}
  const hash=sha(b),cfg=Number(match[1]),batch=pending.filter(q=>q.rfSHA256===hash&&q.stream===index.get(n));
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
   const datum=Math.abs(b.readDoubleLE(q.at)),owner=q.followingExtrusion?.[1];
   const controls={offsetPlusMicrometre:0,shifted:0};
   let eligible=0;
   const hits=[];let otherOwner=0;
   for(const [i,j,L] of all){
    const own=L.filter(x=>x.owner===owner);
    eligible+=Number(own.length>1);
    for(let a=0;a<L.length;a++)for(let z=a+1;z<L.length;z++){
     const f=L[a],v=L[z];
     if(f.body!==v.body||f.owner!==v.owner||f.id===v.id||dist(f.centre,v.centre)>tol
          ||Math.hypot(...cross(f.axis,v.axis))>1e-12||Math.abs(f.r-v.r)<tol)continue;
     const d=Math.abs(f.r-v.r),same=f.owner===owner;
     const sharedStamp=[...new Set(f.faces.filter(w=>w[1]===owner).map(w=>w[2]>>>0))]
                       .filter(s=>v.faces.some(w=>w[1]===owner&&(w[2]>>>0)===s));
     if(same){
      controls.offsetPlusMicrometre+=Number(Math.abs(d-(datum+1e-6))<=tol);
      controls.shifted+=[-4,-2,2,4].filter(o=>Math.abs(d-Math.abs(b.readDoubleLE(q.at+o)))<=tol).length;
     }
     if(Math.abs(d-datum)>tol)continue;
     const item={section:i,state:j,edges:[f.id,v.id],body:f.body,owner:f.owner,sharedStamp,
                 radialDifferenceResidualMetres:Math.abs(d-datum),centreResidualMetres:dist(f.centre,v.centre)};
     if(same)hits.push(item);else otherOwner++;
    }
   }
   rows.push({...q,config:cfg,states:all.length,fail,eligible,matched:hits,otherOwner,controls});
  }
 }
 for(const q of pending)if(!compared.has(q))rows.push({...q,reason:'exact RF archive not found'});
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)));
