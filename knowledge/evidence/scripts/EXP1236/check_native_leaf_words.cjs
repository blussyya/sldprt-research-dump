'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,report]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const SRC=new Map(),seen=new Set(),rows=[],counts={},by={};
const bump=(o,k,n=1)=>o[k]=(o[k]??0)+n;
for(const q of JSON.parse(fs.readFileSync(report,'utf8')).rows){
 if(!SRC.has(q.file))SRC.set(q.file,new Map());
 const p=SRC.get(q.file);
 if(!p.has(q.stream))p.set(q.stream,[]);
 p.get(q.stream).push(q);
}
function nativeNames(nodes,wanted){
 const N=new Map(nodes.map(n=>[n.index,n])),R=new Map();
 for(const a of nodes){
  if(a.type!==81)continue;
  const k=N.get(N.get(a.values.definition)?.values.identifier)?.values.string;
  if(k!=='FACE_ID_2001'&&k!=='EDGE_ID_2001')continue;
  const o=N.get(a.values.owner),w=N.get(a.values.fields[2])?.values.values;
  if(!o||!w||w.length<5||o.type!==(k==='FACE_ID_2001'?14:16))continue;
  const key=w[1]+':'+(w[2]>>>0);
  if(!wanted.has(key))continue;
  if(!R.has(key))R.set(key,[]);
  R.get(key).push([k==='FACE_ID_2001'?'face':'edge',w[0],o.values.node_id??o.index,w[4],w.length-4]);
 }
 return R;
}
function finalize(states,first,second,x,other){
 const P=[],S=[],ctrl=[0,0,0,0],typed={},ownerStates=[0,0];
 for(const [part,group,m]of states){
  const a=m.get(first)??[],b=m.get(second)??[];
  ownerStates[0]+=+Boolean(a.length);ownerStates[1]+=+Boolean(b.length);
  const p=a.filter(v=>v[3]===x).map(v=>v.slice(0,3).concat(v[4])), q=b.filter(v=>v[3]===x).map(v=>v.slice(0,3).concat(v[4]));
  if(p.length)P.push([part,group,p]);
  if(q.length)S.push([part,group,q]);
  for(const hit of p)bump(typed,hit[0]+':'+hit[1]+':'+hit[3]);
  for(const [n,v]of other.entries())ctrl[n]+=+a.some(row=>row[3]===v);
 }
 return {P,S,ctrl,typed,ownerStates};
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),Q=SRC.get(h);
 if(!Q||seen.has(h))continue;
 seen.add(h);
 const map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),all=P.streams(raw);
 for(const [i,R]of Q){
  const scope=map.streams.find(s=>s.id===i).name,part=scope.replace(/-ResolvedFeatures$/,'-Partition'),b=Buffer.from(all[scope]);
  const choose=all[part]??(scope.endsWith('Config-0-ResolvedFeatures')&&map.streams.filter(q=>q.type==='Config-N-ResolvedFeatures').length===1?all.Partition:null);
  const records=[],wanted=new Set();
  function identity(p){return b.readUInt32LE(p)+':'+b.readUInt32LE(p+4);}
  for(const q of R){
   const at=q.at,first=identity(at-8),second=identity(at+12);
   if(q.feature!==b.readUInt32LE(at+12))throw Error('archive evidence mismatch');
   wanted.add(first);wanted.add(second);
   records.push([q,first,second,b.readInt32LE(at),[-4,-2,2,4].map(d=>b.readInt32LE(at+d))]);
  }
  const states=[];
  if(choose){
   const s=P.sections(choose,0).out;
   for(const [part,a]of s.entries()){
    if(a.kind!=='partition')continue;
    const raw=Buffer.from(a.body),r=XT.parse(raw,true);
    if(r.error)continue;
    states.push([part,null,nativeNames(r.nodes,wanted)]);
    if(s[part+1]?.kind!=='deltas')continue;
    const tail=[];
    const j=delta(Buffer.from(s[part+1].body),{bytes:raw,parsed:r},XT,(g,v)=>tail.push([part,g.id,nativeNames([...v.values()],wanted)]));
    if(!j.error&&!Object.keys(j.mismatch??{}).length)states.push(...tail);
   }
  }
  for(const [q,a,b,k,shifts]of records){
   const r=finalize(states,a,b,k,shifts),byCode=by[q.code]??={};
   for(const d of [counts,byCode]){
    bump(d,'rows');
    bump(d,'nativeScopes',+Boolean(states.length));
    bump(d,'precedingNamedIdentity',+Boolean(r.ownerStates[0]));
    bump(d,'followingNamedIdentity',+Boolean(r.ownerStates[1]));
    bump(d,'precedingFirstSuffix',+Boolean(r.P.length));
    bump(d,'followingFirstSuffix',+Boolean(r.S.length));
    bump(d,'precedingOneWordSuffix',+r.P.some(hit=>hit[2].some(x=>x[3]===1)));
    bump(d,'onlyPrecedingPrefix',+Boolean(r.P.length&&!r.S.length));
    bump(d,'onlyFollowingPrefix',+Boolean(r.S.length&&!r.P.length));
    bump(d,'differentIdentities',+(a!==b));
    bump(d,'samePrefixBothIds',+Boolean(r.P.length&&r.S.length&&a!==b));
    bump(d,'shiftedPreceding',+r.ctrl.some(Boolean));
   }
   rows.push({file:h.slice(0,8),code:q.code,stream:i,at:q.at,sameName:a===b,
              precedingFeature:Number(a.split(':')[0]),followingFeature:q.feature,leaf:k,states:states.length,...r});
  }
 }
}
if(seen.size!==SRC.size)throw Error('missing fixture');
console.log(JSON.stringify({counts,by,rows:rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.at-b.at)}));
