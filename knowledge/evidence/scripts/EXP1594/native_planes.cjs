'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC]=process.argv.slice(2).map(x=>p.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const W=new Map(),rows=[],tol=1e-9;
const input=JSON.parse(fs.readFileSync(SC));
for(const q of (input.rows??input)){
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push(q);
}
const sha=b=>createHash('sha256').update(b).digest('hex');
const dot=(a,b)=>a.reduce((v,x,j)=>v+x*b[j],0), sub=(a,b)=>a.map((v,i)=>v-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const tuple=(b,p)=>[0,8,16].map(d=>b.readDoubleLE(p+d));
const txt=v=>Array.isArray(v)?v.join(''):v;
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw);
 if(!W.has(h))continue;
 const pending=W.get(h),A=L.archive(raw);W.delete(h);
 const binary=A.ole?O.read(raw):null;
 const entries=binary?binary.entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const slot=e=>[e.name,e.start??e.dataStart,e.size,e.compSize??null].join('|');
 const index=new Map();
 entries.forEach((e,i)=>{const k=slot(e); if(!index.has(k))index.set(k,[]);index.get(k).push(i);});
 const checked=new Set();
 for(const [n,E]of A.by){
  const match=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
  if(!match)continue;
  const b=A.ole?Buffer.from(binary.stream(E)):z.inflateRawSync(raw.subarray(E.dataStart,E.dataStart+E.compSize),{maxOutputLength:E.size});
  if(!A.ole){assert.equal(b.length,E.size);assert.equal(Z.crc32(b),E.crc);}
  const hash=sha(b),cfg=Number(match[1]),batch=pending.filter(q=>{
    const ids=index.get(slot(E));
    return q.rfSHA256===hash&&ids?.length===1&&ids[0]===q.stream;
  });
  if(!batch.length)continue;
  for(const q of batch){assert(!checked.has(q));checked.add(q);}
  const sec=A.exact('Config-'+cfg+'-Partition')??(cfg===0?A.exact('Partition'):null);
  if(!sec){for(const q of batch)rows.push({...q,config:cfg,reason:'missing partition'});continue;}
  const r=P.sections(A.read(sec),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
  if(r.error){for(const q of batch)rows.push({...q,config:cfg,reason:'partition sections refused'});continue;}
  const all=[],refused=[];
  for(const [i,s] of r.out.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),base=X.parse(bytes,true);
   if(base.error||!base.terminated||base.consumed!==base.total){refused.push([i,'parse']);continue;}
   const states=[['base',base.nodes]];
   if(r.out[i+1]?.kind==='deltas'){
    const D=delta(Buffer.from(r.out[i+1].body),{bytes,parsed:base},X,(g,M)=>states.push([g.id,[...M.values()]]));
    if(D.error||Object.keys(D.mismatch??{}).length){refused.push([i,'replay']);continue;}
   }
   for(const [v,nodes] of states){
    const N=new Map(nodes.map(t=>[t.index,t])),planes=[];
    for(const t of nodes){
     if(t.type!==81)continue;
     const type=txt(N.get(N.get(t.values.definition)?.values.identifier)?.values.string);
     if(type!=='FACE_ID_2001')continue;
     const f=N.get(t.values.owner),plane=N.get(f?.values.surface);
     if(f?.name!=='FACE'||plane?.name!=='PLANE')continue;
     const w=t.values.fields.flatMap(k=>N.get(k)?.type===82?Array.from(N.get(k).values.values):[]);
     const q=plane.values.normal, len=Math.hypot(...q);
     if(len>0&&w.length>=3)planes.push([f.values.node_id,w,plane.values.pvec,q.map(x=>x/len),q]);
    }
    all.push([i,v,planes]);
   }
  }
  for(const q of batch){
   const actual=[tuple(b,q.poseAt),tuple(b,q.poseAt+24)],shift=[-4,-2,2,4].map(d=>[tuple(b,q.poseAt+d),tuple(b,q.poseAt+24+d)]);
   function hit([o,v],x){
    if(![...o,...v].every(Number.isFinite)||Math.abs(Math.hypot(...v)-1)>1e-12)return null;
    return [Math.abs(dot(sub(o,x[2]),x[3])),Math.hypot(...cross(v,x[3])),Math.hypot(...sub(o,x[2]))];
   }
   let matchingName=0,shifted=0,others=0;
   const matched=[];
   for(const [u,v,planes] of all)for(const t of planes){
    const named=t[1][1]===q.feature && (t[1][2]>>>0)===q.stamp;
    const m=hit(actual,t),positive=m&&m[0]<=tol&&m[1]<=1e-12;
    if(named){
     matchingName++;
     shifted+=shift.map(x=>hit(x,t)).filter(x=>x&&x[0]<=tol&&x[1]<=1e-12).length;
     if(positive)matched.push({state:[u,v],face:t[0],name:t[1],dist:m,
      pointBitExact:actual[0].every((x,j)=>Object.is(x,t[2][j])),
      normalBitExact:actual[1].every((x,j)=>Object.is(x,t[4][j])),
      orientationDot:dot(actual[1],t[3])});
    }else others+=Number(positive);
   }
   rows.push({...q,config:cfg,states:all.length,refused,matchingName,otherCoplanar:others,shiftedMatches:shifted,matched});
  }
 }
 assert.equal(checked.size,pending.length);
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.poseAt-b.poseAt)));
