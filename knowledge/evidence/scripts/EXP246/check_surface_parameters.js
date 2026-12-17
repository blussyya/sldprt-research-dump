'use strict';
const fs=require('node:fs'),p=require('node:path'),Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [root,maps,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(p.join(source,'src/parasolid/partition'));
const {parse}=require(p.join(source,'src/parasolid/xt'));
const {build}=require(p.join(source,'src/brep/native'));
const {surfaceEval}=require(p.join(source,'src/geom/eval'));
const {extractDisplayLists}=require(p.join(source,'src/display'));
const H=b=>createHash('sha256').update(b).digest('hex');
const stats={}, rows=[], seen=new Set(), failures=[];
const inc=(k,n=1)=>{stats[k]=(stats[k]??0)+n;};
const good=['plane','cylinder','cone','sphere','torus','bspline','offset','swept','spun'];
const typeOf={4001:'plane',4002:'cylinder',4003:'cone',4004:'sphere',4005:'torus',4006:'bspline',4008:'offset',4009:'swept',4010:'spun'};
function measure(face,f){
 const [u,v]=f.metadata.scalarArrays.map(q=>q.values);
 const s=face.surface;
 const base={direct:0,swapped:0,shifted:0,neg:0,invertAxis:0};
 const count={direct:0,swapped:0,shifted:0,neg:0,invertAxis:0};
 const at=(u,v)=>{
  if(s.type==='cone')v/=Math.cos(s.angle);
  return surfaceEval(s,u,v).p;
 };
 for(let i=0;i<f.vertexCount;i++){
  const xyz=f.vertices.slice(3*i,3*i+3),j=(i+1)%f.vertexCount;
  for(const [k,uu,vv] of [['direct',u[i],v[i]],['swapped',v[i],u[i]],['shifted',u[j],v[j]],['neg',-u[i],v[i]],['invertAxis',u[i],-v[i]]]){
   let p;
   try{p=at(uu,vv);}catch{p=[Infinity,Infinity,Infinity];}
   let e=Math.hypot(...p.map((v,j)=>v-xyz[j]));
   if(!Number.isFinite(e))e=Infinity;
   base[k]=Math.max(base[k],e);
   count[k]+=e<=1e-6;
  }
 }
 return [base,count];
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
   if(!good.includes(face.surface.type)||typeOf[m.typeTag]!==face.surface.type){
    inc('invalidOrOtherType');continue;
   }
   const k=face.surface.type;
   inc(k+'.matchedType');
   const [errs,counts]=measure(face,f);
   for(const field of Object.keys(errs)){
    inc(k+'.all.'+field,Number(errs[field]<=1e-6));if(field==='direct')inc(k+'.all10um',Number(errs[field]<=1e-5));
    inc(k+'.vertices.'+field,counts[field]);
   }
   inc(k+'.verticesCompared',f.vertexCount);
   rows.push([d.slice(0,8),map.version,ds.id,id,src.name,k,f.vertexCount,errs]);
  }
 }
}
console.log(JSON.stringify({stats,rows,failures},null,2));
