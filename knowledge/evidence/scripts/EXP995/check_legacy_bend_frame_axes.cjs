'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{delta}=require('../EXP659/delta_with_forks.cjs');
const [reader,root,maps,args]=process.argv.slice(2).map(x=>p.resolve(x));
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const P=require(p.join(reader,'src/parasolid/partition')),XT=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval'));
const {dot,cross,norm}=G;
const R=JSON.parse(fs.readFileSync(args)),sha=R[0].file,hash=b=>createHash('sha256').update(b).digest('hex');
assert(R.every(r=>r.file===sha));
const fixture=fs.readdirSync(root,{recursive:true}).filter(v=>/\.sldprt$/i.test(v)).map(v=>p.join(root,v))
 .find(v=>hash(fs.readFileSync(v))===sha);
const b=fs.readFileSync(fixture),K=P.streams(b,codec);
const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,sha+'.json.gz'))));
const rows=[];
function check(M,scope,state,Q){
 const targets=Q.filter(q=>q.match[0]===scope&&q.match[1]===state);
 if(!targets.length)return;
 const B=build(M),a=1e-11,T=1e-9;
 for(const q of targets){
  const body=q.match[2],m=q.matrix,t=q.translation;
  const planes=B.faces.filter(f=>f.body===body&&f.surface.type==='plane'),stats={};
  for(const [k,n] of [['row',m.slice(6,9)],['column',[m[2],m[5],m[8]]]]){
   const compatible=planes.filter(p=>norm(cross(n,p.surface.n))<=a);
   const compare=dz=>compatible.map(f=>{
    const residual=dot(f.surface.p,n)+dz;
    return {face:f.id,residual};
   }).sort((a,b)=>Math.abs(a.residual)-Math.abs(b.residual));
   const v=compare(t[2]),back=compare(-t[2]),shift=compare(t[2]+1e-6),world=compare(dot(n,t));
   stats[k]={parallel:compatible.length,nearest:v[0]??null,passed:v.filter(q=>Math.abs(q.residual)<=T).map(q=>q.face),
    reverseShift:back.filter(q=>Math.abs(q.residual)<=T).length,worldShift:world.filter(q=>Math.abs(q.residual)<=T).length,
    micrometreControl:shift.filter(q=>Math.abs(q.residual)<=T).length};
  }
  rows.push({file:q.file,stream:q.stream,atom:q.atom,owner:q.owner,scope,state,body,translation:t,stats});
 }
}
for(const id of [...new Set(R.map(q=>q.stream))]){
 const q=R.filter(r=>r.stream===id),key=ix.streams[id].name.replace(/ResolvedFeatures$/,'Partition');
 const sections=P.sections(K[key],0).out;
 for(const [i,s]of sections.entries()){
  if(s.kind!=='partition')continue;
  const raw=Buffer.from(s.body),M=XT.parse(raw,true);
  check(M,i,'final',q);
  if(sections[i+1]?.kind!=='deltas')continue;
  const result=delta(Buffer.from(sections[i+1].body),{bytes:raw,parsed:M},XT,(g,live)=>{
   check({...M,nodes:[...live.values()]},i,g.id,q);
  });
  assert(!result.error);
 }
}
assert.equal(rows.length,R.length);
console.log(JSON.stringify(rows.sort((a,b)=>a.stream-b.stream||a.atom-b.atom),null,2));
