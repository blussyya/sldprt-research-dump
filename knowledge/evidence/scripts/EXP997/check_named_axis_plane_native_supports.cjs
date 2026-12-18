'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),G=require(p.join(reader,'src/geom/eval'));
const {dot,sub,cross,add,mul,norm,unit,dist}=G;
const R=JSON.parse(fs.readFileSync(args)).rows.filter(q=>q.refs?.length===2),sha=R[0].file;
assert(R.every(r=>r.file===sha));
const hash=b=>createHash('sha256').update(b).digest('hex');
const f=fs.readdirSync(root,{recursive:true}).filter(n=>/\.sldprt$/i.test(n)).map(v=>p.join(root,v))
 .find(n=>hash(fs.readFileSync(n))===sha);
const bytes=fs.readFileSync(f),all=P.streams(bytes,codec);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
const rows=[];
function supports(x){
 const N=new Map(x.nodes.map(n=>[n.index,n])),s=x.nodes.filter(v=>v.name==='FACE')
  .map(f=>({f,s:N.get(f.values.surface)})).filter(x=>x.s?.name==='CYLINDER');
 return s;
}
function check(s,q,key,stream,store){
 const choose=(r,shift)=>{
  const A=add(r.point,shift);
  return s.flatMap(x=>{
   const P=x.s.values;
   if(norm(cross(r.direction,P.axis))>1e-11)return [];
   const e=norm(cross(sub(A,P.pvec),P.axis));
   return e<=1e-9?[{x,e}]:[];
  });
 };
 const A=q.refs.map(r=>choose(r,[0,0,0])),C=q.refs.map(r=>choose(r,[1e-6,0,0]));
 if(stream===q.stream)store.falseShift+=C.every(a=>a.length);
 if(!A.every(a=>a.length))return;
 const i=A[0][0],j=A[1][0],u=unit(i.x.s.values.axis);
 const oriented=dot(u,q.refs[0].direction)>0?u:mul(u,-1);
 const derived=unit(cross(oriented,sub(j.x.s.values.pvec,i.x.s.values.pvec)));
 const planeD=dot(i.x.s.values.pvec,derived);
 const err=Math.max(...A.flat().map(v=>v.e));
 if(stream!==q.stream){
  store.otherConfigurations[stream]=(store.otherConfigurations[stream]??0)+1;
  return;
 }
 store.matches.push({state:key,candidates:A.map(a=>a.map(z=>z.x.f.values.node_id).sort((a,b)=>a-b)),
  maxAxisErrorMetres:err,normalError:dist(derived,q.normal),planeOffsetErrorMetres:Math.abs(planeD-dot(q.origin,q.normal))});
}
const by=new Map(R.map(q=>[q.stream,{stream:q.stream,plane:q.parent,states:0,falseShift:0,matches:[],otherConfigurations:{}}]));
for(const q of R){
 const key=ix.streams[q.stream].name.replace(/ResolvedFeatures$/,'Partition'),r=by.get(q.stream);
 if(!all[key]){r.missingPartition=true;continue;}
 function visit(x,key){
  const geometry=supports(x);
  r.states++;
  for(const target of R)check(geometry,target,key,q.stream,by.get(target.stream));
 }
 const sections=P.sections(all[key],0).out;
 for(const [i,s]of sections.entries()){
  if(s.kind!=='partition')continue;
  const bytes=Buffer.from(s.body),x=XT.parse(bytes,true);
  if(x.error){r.invalidHeads=(r.invalidHeads??0)+1;continue;}
  visit(x,i+':head');
  if(sections[i+1]?.kind!=='deltas')continue;
  const out=delta(Buffer.from(sections[i+1].body),{bytes,parsed:x},XT,(g,live)=>{
   visit({...x,nodes:[...live.values()]},i+':'+g.id);
  });
  if(out.error)r.invalidDeltas=(r.invalidDeltas??0)+1;
 }
}
console.log(JSON.stringify({file:sha,rows:[...by.values()]},null,1));
