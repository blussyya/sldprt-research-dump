'use strict';

// EXP-935. Test missing saved display IDs against all available native replay states.
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader]=process.argv.slice(2).map(v=>p.resolve(v));
const W=['0132519a','543861c9','a0ab30c8','09d353a9','2f121983'];
const S=require(p.join(reader,'src/index.js')),P=S.parasolid.partition,XT=S.parasolid.xt,{build}=require(p.join(reader,'src/brep/native'));
const {TAG_TYPE,residual}=require(p.join(reader,'src/brep/display-join.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {topology}=S.parasolid;
const counts=[];
function ids(V,type){
 return new Set(V.nodes.filter(n=>n.type===type).flatMap(n=>[n.values.node_id,n.values.section_node_id]).filter(Number.isInteger));
}
function faceGeometry(display,native){
 const m=display.metadata,I=m?.rawId;
 const want=TAG_TYPE[m?.typeTag];
 if(want&&want!==native.surface.type)return null;
 if(residual(native.surface,[0,0,0])===null)return null;
 const R=[];
 for(let j=0;j<display.vertices.length;j+=3){
  R.push(Math.abs(residual(native.surface,Array.from(display.vertices.slice(j,j+3)))));
 }
 R.sort((a,b)=>a-b);
 return {n:R.length,median:R[R.length>>1],p95:R[Math.floor(R.length*.95)],max:R.at(-1)};
}
function audit(b,h,ix){
 const D=S.parse(b).faces.filter(f=>f.metadata);
 const base=S.readBrep(b),normal=base.parsed,baseIds=ids(normal,14);
 const Z=D.filter(f=>!baseIds.has(f.metadata.rawId));
 const raw=P.streams(b),conf=ix.streams.filter(v=>v.type==='Config-N-Partition');
 const counters=Object.fromEntries(Object.entries(raw).filter(([k,v])=>/(^|\/)(ModelStamps|DLUpdateStamp)$/.test(k)).map(([k,b])=>
   [k.split('/').at(-1),Buffer.from(b).readUInt32LE(/ModelStamps$/.test(k)?4:0)]));
 const observations=[],pool=new Set();
 for(const c of conf){
  let withId=0,seen=0;
  const from=raw[c.name];if(!from)continue;
  const F=P.sections(from,0);if(F.error)throw Error(F.error);
  const sections=F.out;
  function state(V,which,group){
   const check=topology(V);
   if(check.errors.length)throw Error('invalid native state '+h.slice(0,8));
   seen++;
   const got=ids(V,14),H=Z.filter(f=>got.has(f.metadata.rawId));
   if(!H.length)return;
   withId++;
   for(const f of H)pool.add(f.metadata.rawId);
   let A;try{A=build(V);}catch{}
   const rows=H.map(f=>{
    const k=f.metadata.rawId,m=f.metadata;
    const M=A?.faces.filter(q=>q.displayId===k)??[];
    const checked=M.map(a=>{
     const g=faceGeometry(f,a);
     const em=(m.edgeRecords??[]).map(e=>e.id);
     const edges=new Set(a.loops.flatMap(l=>l.coedges.map(v=>{
      const e=A.edges.get(v.edge);return e.displayId??e.id;
     })));
     const edgeHit=em.filter(x=>edges.has(x)).length;
     return {face:a.id,type:a.surface.type,valid:g!==null&&g.median<=1e-5,stats:g,
              edges:em.length,edgeHit};
    });
    return {rawId:k,candidates:checked};
   });
   observations.push({config:c.id,which,group,rows});
  }
  for(const [j,s]of sections.entries()){
   if(s.kind!=='partition')continue;
   const b=Buffer.from(s.body),base=XT.parse(b,true);if(base.error)throw Error(base.error);
   state(base,'final',j);
   if(sections[j+1]?.kind!=='deltas')continue;
   const replay=delta(Buffer.from(sections[j+1].body),{bytes:b,parsed:base},XT,
                      (g,live)=>state({...base,nodes:[...live.values()]},g.id,j));
   if(replay.error||Object.keys(replay.mismatch??{}).length)throw Error(JSON.stringify(replay.error??replay.mismatch));
  }
  counts.push({file:h.slice(0,8),id:c.id,seen,withId});
 }
 return {h,baseSource:base.source,tagged:D.length,absent:Z.length,missingIds:Z.map(q=>q.metadata.rawId).sort((a,b)=>a-b),distinctMissing:new Set(Z.map(f=>f.metadata.rawId)).size,
         counters,oldRawIds:pool.size,observations};
}
const out=[];
for(const dir of ['test files original','test files new','test files online']){
 const path=p.join(root,dir);
 for(const name of fs.readdirSync(path,{recursive:true})){
  if(!name.toLowerCase().endsWith('.sldprt'))continue;
  const b=fs.readFileSync(p.join(path,name)),h=createHash('sha256').update(b).digest('hex');
  if(!W.includes(h.slice(0,8))||out.some(r=>r.h===h))continue;
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  out.push(audit(b,h,ix));
 }
}
for(const r of out){
 const m={ '0132519a':16,'543861c9':67,'a0ab30c8':27,'09d353a9':38,'2f121983':0 }[r.h.slice(0,8)];
 if(r.absent!==m||r.oldRawIds)throw Error('unexpected replay or baseline ID result '+r.h.slice(0,8));
}
if(out.length!==W.length)throw Error('missing fixture');
console.log(JSON.stringify({out,counts},null,2));
