'use strict';
const fs=require('node:fs'),path=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const wanted=new Map(),seen=new Set(),rows=[],counts={};
const T=1e-9,ANG=1e-12;
const count=(k,n=1)=>(counts[k]=(counts[k]??0)+n);
const dot=(a,b)=>a.reduce((v,x,j)=>v+x*b[j],0),sub=(a,b)=>a.map((v,i)=>v-b[i]),len=Math.hypot;
for(const r of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 if(!wanted.has(r.file))wanted.set(r.file,new Map());
 const w=wanted.get(r.file);
 if(!w.has(r.stream))w.set(r.stream,[]);
 w.get(r.stream).push(r);
}
function snapshot(nodes,keys){
 const N=new Map(nodes.map(n=>[n.index,n])),planes=new Map(),names=new Map(),vertices=[];
 for(const o of nodes){
  if(o.type===14){
   const s=N.get(o.values.surface);
   if(s?.type!==50||!s.values.pvec||!s.values.normal)continue;
   const body=N.get(o.values.shell??o.values.front_shell)?.values.body;
   planes.set(o.index,{id:o.values.section_node_id??o.values.node_id??o.index,body:body??null,p:s.values.pvec,n:s.values.normal});
  }else if(o.type===18){
   const p=N.get(o.values.point);
   if(p?.type===29&&p.values.pvec)vertices.push(p.values.pvec);
  }
 }
 for(const a of nodes){
  if(a.type!==81||N.get(N.get(a.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=planes.get(a.values.owner),v=N.get(a.values.fields[2])?.values.values;
  if(!f||!v||v.length<5)continue;
  const key=v[1]+':'+(v[2]>>>0);
  if(!keys.has(key))continue;
  if(!names.has(key))names.set(key,[]);
  names.get(key).push([v[4],v.length-4,f]);
 }
 return {planes,names,vertices};
}
function support(state,origin,normal,point,key,leaf){
 const distance=f=>Math.abs(dot(normal,sub(f.p,origin))),parallel=f=>Math.abs(Math.abs(dot(normal,f.n))-1)<=ANG;
 const plane=[...state.planes.values()].filter(f=>parallel(f));
 const coplanar=plane.filter(f=>distance(f)<=T);
 const f=state.names.get(key)??[];
 const hit=f.filter(([w,n,p])=>n===1&&w===leaf&&parallel(p)&&distance(p)<=T);
 const plus=f.filter(([w,n,p])=>n===1&&w===leaf+1&&parallel(p)&&distance(p)<=T);
 const minus=f.filter(([w,n,p])=>n===1&&w===leaf-1&&parallel(p)&&distance(p)<=T);
 const namedPlane=f.filter(([w,n,p])=>parallel(p)&&distance(p)<=T);
 return {planes:coplanar.length,named:namedPlane.length,oneWord:hit.length,plus:plus.length,minus:minus.length,
         identifiers:hit.map(([w,n,p])=>[p.body,p.id]),shifted:plane.some(p=>Math.abs(dot(normal,sub(p.p,origin))-1e-6)<=T),
         vertex:state.vertices.some(v=>len(...sub(v,point))<=T)};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const bytes=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(bytes).digest('hex'),d=h.slice(0,8),R=wanted.get(d);
 if(!R||seen.has(d))continue;
 seen.add(d);
 const m=JSON.parse(zip.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),streams=P.streams(bytes);
 for(const [i,items] of R){
  const name=m.streams.find(s=>s.id===i).name,seq=name.replace(/-ResolvedFeatures$/i,'-Partition');
  const b=Buffer.from(streams[name]),native=streams[seq]??(seq.endsWith('Config-0-Partition')&&
    m.streams.filter(s=>s.type==='Config-N-ResolvedFeatures').length===1?streams.Partition:null);
  const read3=p=>[0,1,2].map(k=>b.readDoubleLE(p+8*k));
  const source=p=>p===null?[null,null]:[b.readUInt32LE(p)+':'+b.readUInt32LE(p+4),b.readInt32LE(p+8)];
  const sourcePairs=new Map(items.map(r=>[r.tag,source(r.nextSourceAt)]));
  const ownerKeys=new Set([...sourcePairs.values()].map(v=>v[0]));
  const states=[];
  if(native){
   const sections=P.sections(native,0).out;
   for(const [j,s] of sections.entries()){
    if(s.kind!=='partition')continue;
    const raw=Buffer.from(s.body),base=XT.parse(raw,true);
    if(base.error)continue;
    states.push([j,null,snapshot(base.nodes,ownerKeys)]);
    if(sections[j+1]?.kind!=='deltas')continue;
    const tmp=[];
    const replay=delta(Buffer.from(sections[j+1].body),{bytes:raw,parsed:base},XT,(g,v)=>{
     if(g.header[4]===0)tmp.push([j,g.id,snapshot([...v.values()],ownerKeys)]);
    });
    if(!replay.error&&!Object.keys(replay.mismatch??{}).length)states.push(...tmp);
   }
  }
  for(const r of items){
   const point=read3(r.point),origin=read3(r.tag+2),normal=read3(r.tag+26),key=sourcePairs.get(r.tag);
   const matches=states.map(([j,g,s])=>[j,g,support(s,origin,normal,point,key[0],key[1])]);
   const primary=matches.filter(v=>v[1]===null);
   const any=(series,k)=>series.some(([, ,r])=>r[k]);
   const matched=matches.filter(([, ,r])=>r.oneWord);
   const distinct=new Set(matched.flatMap(([, ,r])=>r.identifiers.map(v=>v.join(':'))));
   count('rows'); count('readableNative',+Boolean(matches.length)); count('primaryPlane',+any(primary,'planes'));
   count('anyPlane',+any(matches,'planes')); count('archivedNameRead',+(key[0]!==null));
   count('primaryNamedPlane',+any(primary,'named')); count('anyNamedPlane',+any(matches,'named'));
   count('primaryExactOneWordPlane',+any(primary,'oneWord')); count('anyExactOneWordPlane',+any(matches,'oneWord'));
   count('exactOneWordInHistoryOnly',+(any(matches,'oneWord')&&!any(primary,'oneWord')));
   count('uniqueFaceAndBodyAcrossStates',+(distinct.size===1)); count('uniqueSavedState',+(matched.length===1));
   count('namedLeafPlusOneControl',+any(matches,'plus')); count('namedLeafMinusOneControl',+any(matches,'minus'));
   count('anyPlaneShift1um',+any(matches,'shifted')); count('cornerEqualsNativeVertex1nm',+any(matches,'vertex'));
   rows.push({file:d,stream:i,code:r.code,tag:r.tag,point:r.point,nativeStates:matches.length,
              planePrimary:any(primary,'planes'),planeAny:any(matches,'planes'),namedPrimary:any(primary,'named'),
              namedAny:any(matches,'named'),leafPrimary:any(primary,'oneWord'),leafAny:any(matches,'oneWord'),
              leafHistory:matched.length,distinctFaceBody:distinct.size,controlLeafPlus:any(matches,'plus'),
              controlLeafMinus:any(matches,'minus'),vertex:any(matches,'vertex')});
  }
 }
}
if(seen.size!==wanted.size)throw Error('unseen fixture');
console.log(JSON.stringify({counts,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.tag-b.tag)}));
