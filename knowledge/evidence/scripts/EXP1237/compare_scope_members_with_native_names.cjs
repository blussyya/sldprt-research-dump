'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const files=new Map(),seen=new Set(),rows=[],counts={};
const bump=(o,k,n=1)=>o[k]=(o[k]??0)+n;
for(const row of JSON.parse(fs.readFileSync(report)).rows){
 if(!files.has(row.file))files.set(row.file,new Map());
 const f=files.get(row.file);
 if(!f.has(row.stream))f.set(row.stream,[]);
 f.get(row.stream).push(row);
}
function nativeNames(nodes,wanted){
 const N=new Map(nodes.map(n=>[n.index,n])),R=new Map();
 for(const a of nodes){
  if(a.type!==81)continue;
  const k=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
  if(k!=='FACE_ID_2001'&&k!=='EDGE_ID_2001')continue;
  const o=N.get(a.values.owner),w=N.get(a.values.fields[2])?.values.values;
  if(!o||!w||w.length<5||o.type!==(k==='FACE_ID_2001'?14:16)||!wanted.has(w[1]))continue;
  if(!R.has(w[1]))R.set(w[1],[]);
  R.get(w[1]).push([k==='FACE_ID_2001'?'face':'edge',w[4],w.length-4]);
 }
 return R;
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),Q=files.get(h);
 if(!Q||seen.has(h))continue;
 seen.add(h);
 const map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),all=P.streams(raw);
 for(const [i,R]of Q){
  const scope=map.streams.find(s=>s.id===i).name,part=scope.replace(/-ResolvedFeatures$/,'-Partition');
  const choose=all[part]??(scope.endsWith('Config-0-ResolvedFeatures')&&map.streams.filter(q=>q.type==='Config-N-ResolvedFeatures').length===1?all.Partition:null);
  const wanted=new Set(R.map(r=>r.owner)),states=[];
  if(choose){
   const parts=P.sections(choose,0).out;
   for(const [part,p]of parts.entries()){
    if(p.kind!=='partition')continue;
    const raw=Buffer.from(p.body),r=XT.parse(raw,true);
    if(r.error)continue;
    states.push(nativeNames(r.nodes,wanted));
    if(parts[part+1]?.kind!=='deltas')continue;
    const tail=[];
    const j=delta(Buffer.from(parts[part+1].body),{bytes:raw,parsed:r},XT,(g,v)=>tail.push(nativeNames([...v.values()],wanted)));
    if(!j.error&&!Object.keys(j.mismatch??{}).length)states.push(...tail);
   }
  }
  for(const r of R){
   const keys=r.memberValues,find=(s,type,all=false)=>{
    const local=s.get(r.owner)??[];
    return keys.filter(k=>local.some(v=>v[0]===type&&v[1]===k&&(all||v[2]===1))).length;
   };
   bump(counts,'rows');
   bump(counts,'nativeScopes',+Boolean(states.length));
   bump(counts,'ownerMatchesNative',+states.some(s=>s.has(r.owner)));
   const q={};
   for(const t of ['face','edge']){
    const cover=states.map(a=>find(a,t)),wide=states.map(a=>find(a,t,true));
    q[t]=Math.max(0,...cover);
    q[t+'AnyPrefix']=Math.max(0,...wide);
    bump(counts,t+'Some',+Boolean(q[t]));
    bump(counts,t+'All',+(q[t]===keys.length));
    bump(counts,t+'AnyPrefixAll',+(q[t+'AnyPrefix']===keys.length));
   }
   rows.push({...r,file:h.slice(0,8),...q});
  }
 }
}
if(seen.size!==files.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,rows}));
