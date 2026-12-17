'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(source,'src/parasolid/partition'));
const {parse}=require(p.join(source,'src/parasolid/xt'));
const {build}=require(p.join(source,'src/brep/native'));
const {surfaceEval,curveRange}=require(p.join(source,'src/geom/eval'));
const {extractDisplayLists}=require(p.join(source,'src/display'));
const H=b=>createHash('sha256').update(b).digest('hex');
const stats={}, rows=[], seen=new Set(), failures=[];
const inc=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
const good=['plane','cylinder','cone','sphere','torus','bspline','offset','swept','spun'];
const typeOf={4001:'plane',4002:'cylinder',4003:'cone',4004:'sphere',4005:'torus',4006:'bspline',4008:'offset',4009:'swept',4010:'spun'};
function ranges(s){
 if(s.type==='offset')return ranges(s.basis);
 if(s.type==='swept'&&s.curve.type==='bspline'){
  const c=s.curve;return [[...curveRange(c),c.periodic,c.closed],null];
 }
 if(s.type==='bspline'){
  return [[s.ku[s.du],s.ku[s.ctrl.length],s.uPeriodic,s.uClosed],
   [s.kv[s.dv],s.kv[s.ctrl[0].length],s.vPeriodic,s.vClosed]];
 }
 return [null,null];
}
function transform(t,r,kind){
 if(!r)return t;
 const [lo,hi,periodic,closed]=r, delta=hi-lo;
 if(!(delta>0)||t>=lo&&t<=hi)return t;
 if(kind==='allWrap'||periodic||closed){
  if(kind==='clamp')return Math.max(lo,Math.min(hi,t));
  return lo+((t-lo)%delta+delta)%delta;
 }
 return t;
}
function measure(face,f){
 const [us,vs]=f.metadata.scalarArrays.map(q=>q.values);
 const s=face.surface, Rs=ranges(s);
 const es={direct:0,closedWrap:0,allWrap:0,clamp:0};
 const n={direct:0,closedWrap:0,allWrap:0,clamp:0};
 let out=0, flagOut=0, openOut=0, openConverted=0, flaggedConverted=0,
  openRegressed=0, flaggedRegressed=0;
 for(let i=0;i<f.vertexCount;i++){
  const [u,v]=[us[i],vs[i]];
  const vals=[u,v], isOut=Rs.map((r,j)=>r&&r[1]>r[0]&&(vals[j]<r[0]||vals[j]>r[1]));
  const flagged=isOut.some((b,j)=>b&&(Rs[j][2]||Rs[j][3]));
  const open=isOut.some((b,j)=>b&&!Rs[j][2]&&!Rs[j][3]);
  out+=isOut.some(Boolean);flagOut+=flagged;openOut+=open;
  const xyz=f.vertices.slice(3*i,3*i+3);
  const hits={};
  for(const k of Object.keys(es)){
   const [a,b]=k==='direct'?vals:vals.map((t,j)=>transform(t,Rs[j],k));
   let e;
   try{e=Math.hypot(...surfaceEval(s,a,b).p.map((x,j)=>x-xyz[j]));}catch{e=Infinity;}
   if(!Number.isFinite(e))e=Infinity;
   es[k]=Math.max(es[k],e);n[k]+=e<=1e-6;hits[k]=e<=1e-6;
  }
  openConverted+=open&&hits.allWrap&&!hits.closedWrap;
  openRegressed+=open&&!hits.allWrap&&hits.closedWrap;
  flaggedConverted+=flagged&&hits.closedWrap&&!hits.direct;
  flaggedRegressed+=flagged&&!hits.closedWrap&&hits.direct;
 }
 return [es,n,{out,flagOut,openOut,openConverted,flaggedConverted,openRegressed,flaggedRegressed},
  Rs,[Math.min(...us),Math.max(...us),Math.min(...vs),Math.max(...vs)]];
}
for(const dir of ['test files new','test files original','test files online']){
 for(const rel of fs.readdirSync(p.join(root,dir),{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(root,dir,rel)), d=H(bytes);
  if(seen.has(d))continue;seen.add(d);
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,d+'.json.gz'))));
  const ds=map.streams.find(s=>s.type==='DisplayLists');if(!ds)continue;
  const all=P.streams(bytes), b=Buffer.from(all[ds.name]);
  const allFaces=extractDisplayLists(b,false).faces;
  const shown=allFaces.filter(f=>f.metadata?.scalarFlag);
  const dc=new Map();for(const f of allFaces){const id=f.metadata?.rawId;if(id!==undefined)dc.set(id,(dc.get(id)??0)+1);}
  if(!shown.length)continue;
  inc('partsWithScalars');
  inc('displayUvFaces',shown.length);
  inc('displayUvVertices',shown.reduce((x,f)=>x+f.vertexCount,0));
  let src, native, natives;
  try{
   src=P.extractPrimary(bytes,all);
   const raw=src.inner;
   const t=parse(raw,true);
   if(t.error)throw Error('native parse');
   native=build(t);
   natives=new Map();for(const x of t.nodes.filter(n=>n.type===14)){const id=x.values.node_id;natives.set(id,(natives.get(id)??0)+1);}
  }catch(e){failures.push([d.slice(0,8),e.message]);continue;}
  const named=new Map(native.faces.map(n=>[n.id,n]));
  for(const f of shown){
   const m=f.metadata,id=m.rawId, face=named.get(id);
   if(!face){inc('noMatchingId');continue;}
   if(dc.get(id)!==1||natives.get(id)!==1){inc('ambiguousId');continue;}
   inc('matchingId');
   if(!good.includes(face.surface.type)||typeOf[m.typeTag]!==face.surface.type||!ranges(face.surface).some(Boolean)){
    inc('invalidOrOtherType');continue;
   }
   const k=face.surface.type;
   inc(k+'.matchedType');
   const [errs,counts,derived,rs,minmax]=measure(face,f);
   for(const field of Object.keys(errs)){
    inc(k+'.all.'+field,Number(errs[field]<=1e-6));if(field==='direct')inc(k+'.all10um',Number(errs[field]<=1e-5));
    inc(k+'.vertices.'+field,counts[field]);
   }
   inc(k+'.verticesCompared',f.vertexCount);
   for(const [q,c] of Object.entries(derived))inc(k+'.'+q,c);
   for(const q of ['closedWrap','allWrap','clamp']){
    if(errs[q]<=1e-6&&errs.direct>1e-6)inc(k+'.recovered.'+q);
    if(errs[q]>1e-6&&errs.direct<=1e-6)inc(k+'.regressed.'+q);
   }
   if(derived.out)rows.push([d.slice(0,8),map.version,ds.id,id,src.name,k,f.vertexCount,errs,counts,derived,rs,minmax]);
  }
 }
}
console.log(JSON.stringify({stats,rows,failures},null,2));
