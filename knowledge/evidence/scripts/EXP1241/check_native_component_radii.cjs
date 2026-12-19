'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,input]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const req=new Map(),seen=new Set(),rows=[],counts={},by={};
const bump=(o,k,n=1)=>o[k]=(o[k]??0)+n;
for(const q of JSON.parse(fs.readFileSync(input)).rows){
 if(!req.has(q.file))req.set(q.file,new Map());
 const d=req.get(q.file);
 if(!d.has(q.stream))d.set(q.stream,[]);
 d.get(q.stream).push(q);
}
function state(N,wanted){
 const atoms=new Map(),mod=new Map(),F=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const id=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(!['ATOM_ID_2001','LAST_BODY_MODIFYING_FEATURE_ID','FACE_ID_2001'].includes(id))continue;
  const o=n.values.owner,w=n.values.fields.flatMap(p=>{
   const q=N.get(p); return q?.type===82?Array.from(q.values.values):[];
  });
  if(id==='FACE_ID_2001'&&w.length>=5&&w[0]===72&&wanted.has(w[1])&&N.get(o)?.type===14){
   if(!F.has(o))F.set(o,new Set());
   F.get(o).add(w[1]);
  }
  if(w.length===1&&N.get(o)?.name==='BODY'){
   if(id==='ATOM_ID_2001')atoms.set(o,w[0]);
   if(id==='LAST_BODY_MODIFYING_FEATURE_ID')mod.set(o,w[0]);
  }
 }
 const runs=new Map(),knownFaces=new Set();
 for(const n of N.values()){
  if(n.type!==14)continue;
  knownFaces.add(n.index);
  const shell=N.get(n.values.shell)??N.get(n.values.front_shell),body=shell?.values.body,owner=mod.get(body);
  if(!atoms.has(body)||!wanted.has(owner)||!F.get(n.index)?.has(owner))continue;
  const s=N.get(n.values.surface);
  if(!s)continue;
  if(!runs.has(owner))runs.set(owner,[]);
  const v=s.values;
  const values=s.name==='TORUS'?[v.minor_radius]:['CYLINDER','SPHERE'].includes(s.name)?[v.radius]:s.name==='BLENDED_EDGE'&&v.blend_type==='R'?v.range?.map(Math.abs)??[]:[];
  runs.get(owner).push({body,face:n.index,type:s.name,values});
 }
 return {atoms,mod,runs,knownFaces};
}
function checked(pack,wanted){
 const sections=P.sections(pack,0).out,states=[],pairs=[];
 for(const [i,p]of sections.entries()){
  if(p.kind!=='partition')continue;
  const bytes=Buffer.from(p.body),parsed=XT.parse(bytes,true);
  if(parsed.error)continue;
  const s=state(new Map(parsed.nodes.map(x=>[x.index,x])),wanted);
  states.push(s);
  if(sections[i+1]?.kind!=='deltas')continue;
  const set=new Map();let first=null;
  const d=delta(Buffer.from(sections[i+1].body),{bytes,parsed},XT,(g,N)=>{
   if(g.prev===0&&g.header[4]===0)first=g.id;
   set.set(g.id,{to:g.to,s:state(N,wanted)});
  });
  if(d.error||Object.keys(d.mismatch??{}).length)continue;
  if(set.has(first))pairs.push([s,set.get(first).s]);
  for(const v of set.values()){
   states.push(v.s);
   if(set.has(v.to))pairs.push([v.s,set.get(v.to).s]);
  }
 }
 return {states,pairs};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),R=req.get(h);
 if(!R||seen.has(h))continue;
 seen.add(h);
 const map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),all=P.streams(raw);
 for(const [i,list]of R){
  const scope=map.streams.find(s=>s.id===i).name,part=scope.replace(/-ResolvedFeatures$/,'-Partition');
  const choose=all[part]??(scope.endsWith('Config-0-ResolvedFeatures')&&map.streams.filter(q=>q.type==='Config-N-ResolvedFeatures').length===1?all.Partition:null);
  const wanted=new Set(list.flatMap(q=>[q.containing,q.following,q.left])), b=Buffer.from(all[scope]);
  const {states,pairs}=choose?checked(choose,wanted):{states:[],pairs:[]};
  for(const q of list){
   const r=b.readDoubleLE(q.scalarAt), shifts=[-4,-2,2,4].map(d=>b.readDoubleLE(q.scalarAt+d));
   const results=[];
   for(const id of [q.containing,q.following,q.left]){
    const matching=states.flatMap(s=>s.runs.get(id)??[]);
    const later=pairs.flatMap(([s,p])=>(s.runs.get(id)??[]).filter(x=>s.atoms.get(x.body)===p.atoms.get(x.body)&&p.mod.get(x.body)!==id&&!p.knownFaces.has(x.face)));
    const exact=x=>x.values.length>0&&x.values.every(v=>Object.is(v,r));
    const direct=matching.filter(exact),safe=later.filter(exact);
    results.push({support:matching.length,matching:direct.map(x=>[x.type,x.face]),fresh:later.length,freshMatches:safe.map(x=>[x.type,x.face]),
                  shiftHits:shifts.some(y=>later.some(x=>x.values.length&&x.values.every(v=>Object.is(v,y)))),
                  valueShiftLater:later.some(x=>x.values.length&&x.values.every(v=>Object.is(v,r+1e-6)))});
   }
   for(const C of [counts,by[q.type]??={}]){
    bump(C,'rows');bump(C,'nativeScope',+Boolean(states.length));
    for(const [n,r] of results.entries()){
     bump(C,n+'matching',+Boolean(r.matching.length));bump(C,n+'freshMatches',+Boolean(r.freshMatches.length));
     bump(C,n+'freshAvailable',+Boolean(r.fresh));bump(C,n+'shift',+r.shiftHits);bump(C,n+'plusMicron',+r.valueShiftLater);
    }
   }
   rows.push({file:h,stream:i,code:q.code,at:q.scalarAt,containing:q.containing,following:q.following,left:q.left,...{results}});
  }
 }
}
if(seen.size!==req.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,by,rows}));
