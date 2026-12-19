'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,scripts,proof,placement,dims]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const G=require(reader+'/src/geom/eval'),{delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const W=new Map(),result=[];
const hasPlacement=new Set(JSON.parse(fs.readFileSync(placement)).candidates.filter(x=>x.matched.some(a=>a.eqSlot)||x.alternate.some(a=>a.mode==='flipU')).map(x=>[x.file,x.stream,x.at].join(':')));
const dimensions=new Map(JSON.parse(fs.readFileSync(dims)).rows.map(x=>[[x.file,x.stream,x.owner].join(':'),x.values]));
for(const r of JSON.parse(fs.readFileSync(proof)).rows){
 const [h,i,code,at,owner,[kind,position],n,faces,kinds,stamp]=r;
 if(!hasPlacement.has([h,i,at].join(':')))continue;
 if(!W.has(h))W.set(h,new Map());
 const S=W.get(h);
 if(!S.has(i))S.set(i,[]);
 S.get(i).push({h,i,code,at,owner,kind,position,n,faces,stamp,dims:dimensions.get([h,i,owner].join(':'))??[]});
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
    s:surf.name,sid:surf.index,radius:surf.values.radius??null,angle:surf.name==='CONE'?Math.atan2(surf.values.sin_half_angle,surf.values.cos_half_angle):null,axis:axial?G.unit(surf.values.axis):null,p:axial?surf.values.pvec:null});
 }
 return out;
}
function test(nodes,t){
 for(const a of rows(nodes)){
  if(a.s!=='CONE'&&a.s!=='CYLINDER')continue;
  const q=t.reads.get([a.owner,a.kind,a.leaf].join(':'))??[];
  for(const r of q){
   if(r.stamp!==a.stamp||!r.faces.some(([b,f])=>b===a.body&&f===a.f))continue;
   if(!t.compared.has(r.at))t.compared.set(r.at,new Map());
   const G=t.compared.get(r.at),key=[a.body,a.f,a.s,a.radius,a.angle].join(':');
   if(G.has(key))continue;
   const marks=[];
   for(const V of r.dims)for(const [shift,value]of V.candidates){
    if(a.radius!=null&&a.radius>0){
     if(Math.abs(a.radius-value/2)<=1e-9)marks.push([V.role,V.kind,V.dim,V.at,V.valueAt,shift,'diameter']);
     if(Math.abs(a.radius-value)<=1e-9)marks.push([V.role,V.kind,V.dim,V.at,V.valueAt,shift,'radius']);
    }
    if(a.angle!=null){
     if(Math.abs(a.angle-value/2)<=1e-10)marks.push([V.role,V.kind,V.dim,V.at,V.valueAt,shift,'fullAngle']);
     if(Math.abs(a.angle-value)<=1e-10)marks.push([V.role,V.kind,V.dim,V.at,V.valueAt,shift,'halfAngle']);
    }
   }
   G.set(key,{body:a.body,face:a.f,type:a.s,radius:a.radius,angle:a.angle,marks});
  }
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
  const T={reads,compared:new Map()};
  for(const [j,v]of sets.entries()){
   if(v.kind!=='partition')continue;
   const B=Buffer.from(v.body),parsed=XT.parse(B,true);
   if(parsed.error)continue;
   test(parsed.nodes,T,[j,null]);
   if(sets[j+1]?.kind!=='deltas')continue;
   const trial={reads,compared:new Map()};
   const r=delta(Buffer.from(sets[j+1].body),{bytes:B,parsed},XT,(g,live)=>test([...live.values()],trial,[j,g.id]));
   if(r.error||Object.keys(r.mismatch??{}).length)continue;
   for(const [at,rows]of trial.compared){
    if(!T.compared.has(at))T.compared.set(at,rows);
    else for(const [k,row]of rows)T.compared.get(at).set(k,row);
   }
  }
  result.push({file:h.slice(0,8),i,code:list[0].code,rows:list.map(x=>({
   at:x.at,owner:x.owner,kind:x.kind,key:x.position,dimensions:x.dims.length,matched:[...(T.compared.get(x.at)?.values()??[])]
  }))});

 }
}
if(W.size)throw Error('missing fixture');
const stats={},shapes={};
for(const f of result)for(const r of f.rows){
 add(stats,'placedNames');
 if(!r.matched.length)continue;
 add(stats,'axial');
 if(r.dimensions)add(stats,'axialWithDimensions');
 const M=new Set(r.matched.flatMap(x=>x.marks.map(m=>[x.type,m[0],m[1],m[2],m[5],m[6]].join(':'))));
 if(M.size)add(stats,'anyMatchingNumber');
 for(const m of M)add(shapes,m);
}
console.log(JSON.stringify({stats,shapes,result},null,1));
