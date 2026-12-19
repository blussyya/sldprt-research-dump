'use strict';

// Use the same owner attribute before comparing a copied fillet radius.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync},wanted=new Map(),counts={},rows=[];
const bump=(s,n=1)=>{counts[s]=(counts[s]??0)+n;};
const E=1e-9;
for(const r of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
  const [h,i,c,l,k,owner,kind,count,view,typed,typedEnd,v,form,copies]=r;
  const starts=copies.filter(k=>copies.includes(k+234)&&copies.includes(k+258));
  if(starts.length!==1)continue;
  const [first]=starts;
  if(!wanted.has(h))wanted.set(h,new Map());
  const m=wanted.get(h);if(!m.has(i))m.set(i,[]);
  m.get(i).push({h,i,c,l,k,typed,v,owner,kind,first});
}
function ownerGroups(nodes,wanted){
  const N=new Map(nodes.map(n=>[n.index,n])), R=new Map();
  for(const n of nodes){
    if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
    const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
    if(f?.type!==14||!w||w.length<4||!wanted.has(w[1]))continue;
    const s=N.get(f.values.surface);
    if(!s)continue;
    const p=s.type===54?s.values.minor_radius:s.type===51||s.type===53?s.values.radius:null;
    const owner=w[1],shell=N.get(f.values.shell)||N.get(f.values.front_shell),body=shell?.values.body;
    if(!Number.isFinite(p)||p<=0||!body)continue;
    if(!R.has(owner))R.set(owner,[]);
    R.get(owner).push([f.values.node_id??f.index,body,s.type,p]);
  }
  return R;
}
function extract(raw,M,i){
  const pieces=[];
  for(const [a,b,k,id,off]of M.spans){
    if(id!==i)continue;
    if(k==='deflate')pieces.push([0,zlib.inflateRawSync(raw.subarray(a,b))]);
    if(k==='stream'||k==='miniStream')pieces.push([off,raw.subarray(a,b)]);
  }
  return Buffer.concat(pieces.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex'),batch=wanted.get(h.slice(0,8));
  if(!batch)continue;wanted.delete(h.slice(0,8));
  const M=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw,codec);
  for(const [i,Q]of batch){
    const meta=M.streams.find(s=>s.id===i),name=meta.name;
    const part=name.replace(/-ResolvedFeatures$/,'-Partition');
    const archive=S[part]??S[part.split('/').at(-1)]??(/^Config-0-ResolvedFeatures$/.test(name)?S.Partition:null);
    const states=[];
    const w=new Set(Q.map(q=>q.owner));
    const b=extract(raw,M,i);
    if(b.length!==meta.n)throw Error('truncated feature archive');
    if(archive){
      const sections=P.sections(archive,0,codec).out;
      for(const [j,s]of sections.entries()){
        if(s.kind!=='partition')continue;
        const source=Buffer.from(s.body),parsed=XT.parse(source,true);
        if(parsed.error)continue;
        states.push([j,null,ownerGroups(parsed.nodes,w)]);
        if(sections[j+1]?.kind!=='deltas')continue;
        const r=[];
        const ok=delta(Buffer.from(sections[j+1].body),{bytes:source,parsed},XT,(g,live)=>r.push([j,g.id,ownerGroups([...live.values()],w)]));
        if(!ok.error&&!Object.keys(ok.mismatch??{}).length)states.push(...r);
      }
    }
    for(const q of Q){
      const x=b.readDoubleLE(q.v),controls=[-4,-2,2,4].map(d=>b.readDoubleLE(q.v+d));
      if(![q.first,q.first+234,q.first+258].every(d=>b.readDoubleLE(q.v+d)===x)){
        throw Error('incorrect copy offsets for checked radius');
      }
      const same=[];
      let shifted=0;
      let changedValue=0;
      const nativeStates=states.filter(y=>y[2].has(q.owner));
      for(const [j,g,r]of nativeStates){
        const v=r.get(q.owner);
        const hits=[];
        for(const [f,body,t,m]of v){
          if(Math.abs(m-x)<=E)hits.push([f,t,Math.abs(m-x),m===x]);
          changedValue+=+(Math.abs(m-x-1e-6)<=E);
          shifted+=controls.filter(y=>Number.isFinite(y)&&Math.abs(m-y)<=E).length;
        }
        if(hits.length)same.push([j,g,hits]);
      }
      const types=[...new Set(same.flatMap(q=>q[2].map(v=>v[1])))].sort();
      for(const type of types)bump('surface:'+type);
      bump('targets');bump('smallFaceScopes',+Boolean(nativeStates.length));bump('exactConfigurationReadable',+Boolean(states.length));
      bump('anyRadiusMatch',+Boolean(same.length));bump('primaryRadiusMatch',+same.some(q=>q[1]===null));
      bump('anyExactBits',+same.some(q=>q[2].some(x=>x[3])));
      bump('shiftedValueMatch',+(shifted>0));bump('plusMicrometreMatch',+(changedValue>0));
      rows.push([q.h,q.i,q.c,q.l,q.v,q.owner,q.first,nativeStates.length,same,shifted,changedValue]);
    }
  }
}
if(wanted.size)throw Error('fixture missing');
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,rows},null,1));
