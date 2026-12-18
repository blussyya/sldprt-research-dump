'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),G=require(p.join(reader,'src/geom/eval'));
const {norm,cross,sub,add}=G;
const R=JSON.parse(fs.readFileSync(args)).rows,sha=R[0].file;
assert(R.every(q=>q.file===sha&&q.kind==='temporary axis'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const f=fs.readdirSync(root,{recursive:true}).filter(n=>/\.sldprt$/i.test(n)).map(n=>p.join(root,n))
 .find(n=>hash(fs.readFileSync(n))===sha);
const bytes=fs.readFileSync(f),all=P.streams(bytes,codec);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
function supports(x){
 const N=new Map(x.nodes.map(n=>[n.index,n])),tag=new Map();
 for(const n of x.nodes){
  if(n.type!==81)continue;
  const f=N.get(n.values.owner),k=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  const v=n.values.fields.flatMap(i=>N.get(i)?.type===82?Array.from(N.get(i).values.values):[]);
  if(k==='FACE_ID_2001'&&f?.type===14){
   if(!tag.has(f.index))tag.set(f.index,[]);
   tag.get(f.index).push(v.slice(0,10));
  }
 }
 const F=x.nodes.filter(n=>n.type===14).flatMap(f=>{
  const s=N.get(f.values.surface);
  if(!s||s.name!=='CYLINDER')return [];
  return [{f,s,tag:tag.get(f.index)??[]}];
 });
 return F;
}
function check(x,r,key,report){
 const S=supports(x);
 function choose(q,shift){
  const P=add(q.point,[0,shift,0]);
  return S.flatMap(s=>{
   const c=s.s.values;
   if(norm(cross(q.direction,c.axis))>1e-11)return [];
   const e=norm(cross(sub(P,c.pvec),c.axis));
   if(e>1e-9)return [];
   const name=(v,key)=>v[0]===83&&v[1]===q.source&&v[2]===q.stamp&&v[4]===key;
   const exact=s.tag.some(t=>name(t,q.axisLocalWord)),wrong=s.tag.some(t=>name(t,21-q.axisLocalWord));
   const mirrored=s.tag.some(t=>t[0]===59&&name(t.slice(4),q.axisLocalWord));
   return [{face:s.f.values.node_id,radiusMetres:c.radius,axisErrorMetres:e,names:s.tag,
    direct:exact,coaxialMirroredSource:mirrored,swappedLocalKey:wrong}];
  });
 }
 const H=r.refs.map(q=>choose(q,0)),W=r.refs.map(q=>choose(q,1e-6));
 report.states++;
 report.shift+=W.every(x=>x.length);
 if(H.every(q=>q.length))report.paired.push({state:key,left:H[0],right:H[1]});
}
const outputs=[];
for(const q of R){
 const key=ix.streams[q.stream].name.replace(/ResolvedFeatures$/,'Partition');
 const out={stream:q.stream,plane:q.plane,states:0,shift:0,paired:[]};
 outputs.push(out);
 const sections=P.sections(all[key],0).out;
 for(const [i,s]of sections.entries()){
  if(s.kind!=='partition')continue;
  const raw=Buffer.from(s.body),x=XT.parse(raw,true);
  assert(!x.error);
  check(x,q,i+':head',out);
  if(sections[i+1]?.kind!=='deltas')continue;
  const res=delta(Buffer.from(sections[i+1].body),{bytes:raw,parsed:x},XT,(g,live)=>check({...x,nodes:[...live.values()]},q,i+':'+g.id,out));
  assert(!res.error);
 }
}
console.log(JSON.stringify({file:sha,rows:outputs},null,1));
