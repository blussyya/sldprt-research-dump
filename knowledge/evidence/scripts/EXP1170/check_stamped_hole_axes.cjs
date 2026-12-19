'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,proof]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const G=require(reader+'/src/geom/eval'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const W=new Map(),result=[];
for(const r of JSON.parse(fs.readFileSync(proof)).rows){
 const [h,i,code,at,owner,[kind,position],n,faces,kinds,stamp]=r;
 if(!W.has(h))W.set(h,new Map());
 const S=W.get(h);
 if(!S.has(i))S.set(i,[]);
 S.get(i).push({h,i,code,at,owner,kind,position,n,faces,stamp});
}
const add=(obj,k,v=1)=>{obj[k]=(obj[k]??0)+v;};
function rows(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])),out=[];
 for(const n of nodes){
  if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w.length!==6||w[0]!==49)continue;
  const surf=N.get(f.values.surface),body=N.get(f.values.shell||f.values.front_shell)?.values.body;
  const axial=['CONE','CYLINDER'].includes(surf?.name)&&surf?.values.axis&&surf?.values.pvec;
  if(body==null||!surf)continue;
  out.push({f:f.values.node_id??f.index,owner:w[1],stamp:w[2]>>>0,kind:w[4],leaf:w[5],body,
    s:surf.name,sid:surf.index,axis:axial?G.unit(surf.values.axis):null,p:axial?surf.values.pvec:null});
 }
 return out;
}
function residual(a,b){
 const axis=G.norm(G.cross(a.axis,b.axis));
 return {axis,offset:G.norm(G.cross(G.sub(a.p,b.p),a.axis))};
}
function test(nodes,t,stage){
 const all=rows(nodes);
 const groups=new Map();
 for(const a of all){
  if(!t.owners.has(a.owner))continue;
  const key=[a.body,a.owner,a.stamp].join(':');
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(a);
 }
 const hits=new Map();
 for(const [key,group]of groups){
  const body=group[0].body,owner=group[0].owner,stamp=group[0].stamp;
  const geometry=new Set();
  for(const a of group){
   const r=t.reads.get([owner,a.kind,a.leaf].join(':'))??[];
   const matching=r.filter(x=>x.stamp===stamp&&x.faces.some(([b,f])=>b===body&&f===a.f));
   if(!matching.length)continue;
   for(const x of matching)if(!hits.has(x.at))hits.set(x.at,new Set());
   for(const x of matching)hits.get(x.at).add(a.s);
   geometry.add(a.f);
  }
  if(!geometry.size)continue;
  const axial=group.filter(a=>a.axis);
  if(axial.length<2)continue;
  for(let j=0;j<axial.length;j++)for(let k=j+1;k<axial.length;k++){
   const a=axial[j],b=axial[k];
   if(a.sid===b.sid||!(geometry.has(a.f)||geometry.has(b.f)))continue;
   const r=residual(a,b),same=a.leaf===b.leaf;
   const isCoaxial=r.axis<=1e-10&&r.offset<=1e-9;
   const key=[stage[0],body,owner,stamp,...[a.f,b.f].sort((x,y)=>x-y),same?1:0].join(':');
   const rec={same,isCoaxial,maxAxis:r.axis,maxOffsetMetres:r.offset,leafPair:[a.leaf,b.leaf].sort((x,y)=>x-y),surfacePair:[a.s,b.s].sort(),kindPair:[a.kind,b.kind].sort((x,y)=>x-y)};
   const old=t.pairs.get(key);
   if(!old)t.pairs.set(key,rec);
   else{
    old.isCoaxial&&=isCoaxial;
    old.maxAxis=Math.max(old.maxAxis,rec.maxAxis);
    old.maxOffsetMetres=Math.max(old.maxOffsetMetres,rec.maxOffsetMetres);
   }
  }
 }
 for(const [at,types]of hits){
  if(!t.types.has(at))t.types.set(at,new Set());
  for(const kind of types)t.types.get(at).add(kind);
 }
}
for(const rel of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(root,rel)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h.slice(0,8));
 if(!Q)continue;
 W.delete(h.slice(0,8));
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),Ss=P.streams(raw,codec);
 for(const [i,list]of Q){
  const stem=M.streams.find(s=>s.id===i).name;
  const b=Ss[stem.replace(/-ResolvedFeatures$/,'-Partition')]??Ss[stem.replace(/Config-0-ResolvedFeatures$/,'Partition')];
  if(!b)throw Error('missing native stream');
  const sets=P.sections(b,0,codec).out;
  const reads=new Map();
  for(const a of list){
   const k=[a.owner,a.kind,a.position].join(':');
   if(!reads.has(k))reads.set(k,[]);
   reads.get(k).push(a);
  }
  const T={owners:new Set(list.map(a=>a.owner)),reads,pairs:new Map(),types:new Map()};
  for(const [j,v]of sets.entries()){
   if(v.kind!=='partition')continue;
   const B=Buffer.from(v.body),parsed=XT.parse(B,true);
   if(parsed.error)continue;
   test(parsed.nodes,T,[j,null]);
   if(sets[j+1]?.kind!=='deltas')continue;
   const trial={owners:T.owners,reads,pairs:new Map(),types:new Map()};
   const r=delta(Buffer.from(sets[j+1].body),{bytes:B,parsed},XT,(g,live)=>test([...live.values()],trial,[j,g.id]));
   if(r.error||Object.keys(r.mismatch??{}).length)continue;
   for(const [at,types]of trial.types){
    if(!T.types.has(at))T.types.set(at,new Set());
    for(const kind of types)T.types.get(at).add(kind);
   }
   for(const [key,rec]of trial.pairs){
    const old=T.pairs.get(key);
    if(!old)T.pairs.set(key,rec);
    else{
     old.isCoaxial&&=rec.isCoaxial;
     old.maxAxis=Math.max(old.maxAxis,rec.maxAxis);
     old.maxOffsetMetres=Math.max(old.maxOffsetMetres,rec.maxOffsetMetres);
    }
   }
  }
  result.push({file:h.slice(0,8),i,code:list[0].code,rows:list.map(x=>[x.at,x.owner,x.kind,x.position,[...(T.types.get(x.at)??[])].sort()]),
               pairs:[...T.pairs].map(([key,a])=>{const parts=key.split(':').map(Number);parts.splice(3,1);return [parts,a];})});
 }
}
if(W.size)throw Error('missing fixture');
const surfaces={},pairs={},extrema={};
for(const t of result){
 for(const r of t.rows){
  if(!surfaces[r[2]])surfaces[r[2]]={};
  add(surfaces[r[2]],r[4].join(':')||'unmatched');
 }
 for(const [,x]of t.pairs){
  const label=x.same?'sameSecondWord':'differentSecondWord';
  add(pairs,label);
  if(x.isCoaxial)add(pairs,label+'Coaxial');
  if(x.same){
   extrema.maxSameWordAxis=Math.max(extrema.maxSameWordAxis??0,x.maxAxis);
   extrema.maxSameWordOffsetMetres=Math.max(extrema.maxSameWordOffsetMetres??0,x.maxOffsetMetres);
  }
 }
}
console.log(JSON.stringify({surfaces,pairs,extrema,result},null,1));
