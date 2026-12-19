'use strict';

// Use the saved owner attribute and a single parallel separation before comparing the scalar.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {dot,sub,cross,norm,unit}=require(reader+'/src/geom/eval');
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync},wanted=new Map(),counts={},rows=[];
const bump=(s,n=1)=>{counts[s]=(counts[s]??0)+n;};
const E=1e-9,ANG=1e-12;
for(const r of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
  const [h,i,c,l,k,z,v,mode,owner,kind]=r;
  if(!['Extrusion','Cut'].includes(kind)||!Number.isInteger(owner))continue;
  if(!wanted.has(h))wanted.set(h,new Map());
  const m=wanted.get(h);if(!m.has(i))m.set(i,[]);
  m.get(i).push({h,i,c,l,k,z,v,mode,owner,kind});
}
function ownerGroups(nodes,wanted){
  const N=new Map(nodes.map(n=>[n.index,n])), R=new Map();
  for(const n of nodes){
    if(n.type!==81||N.get(N.get(n.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
    const f=N.get(n.values.owner),w=N.get(n.values.fields[2])?.values?.values;
    if(f?.type!==14||!w||w.length<4||!wanted.has(w[1]))continue;
    const s=N.get(f.values.surface);
    if(s?.type!==50)continue;
    const owner=w[1],shell=N.get(f.values.shell)||N.get(f.values.front_shell),body=shell?.values.body;
    const p=s.values.pvec,v=s.values.normal;
    if(!p||!v||!p.every(Number.isFinite)||!v.every(Number.isFinite)||norm(v)<1e-8||!body)continue;
    if(!R.has(owner))R.set(owner,[]);
    R.get(owner).push([f.values.node_id??f.index,body,unit(v),p]);
  }
  return R;
}
function compare(groups){
  const variants=[];
  let pairs=0;
  for(let j=0;j<groups.length;j++)for(let k=j+1;k<groups.length;k++){
    const [f,body,n,p]=groups[j],[g,b,m,q]=groups[k];
    if(f===g||body!==b||norm(cross(n,m))>ANG)continue;
    const v=Math.abs(dot(sub(q,p),n));
    if(v<E)continue;
    pairs++;
    const t=variants.find(x=>Math.abs(x[0]-v)<=E);
    if(t)t[1].push([f,g]);
    else variants.push([v,[[f,g]]]);
  }
  return {pairs,variants};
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
    const oneLegacy=/(^|\/)Config-0-ResolvedFeatures$/.test(name)&&
      M.streams.filter(s=>/(?:^|\/)Config-\d+-ResolvedFeatures$/.test(s.name)).length===1;
    const archive=S[part]??S[part.split('/').at(-1)]??
      (oneLegacy?S[name.replace(/Config-0-ResolvedFeatures$/,'Partition')]??S.Partition:null);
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
      const known=[];
      const nativeStates=states.filter(y=>y[2].has(q.owner)).map(([j,g,r])=>[j,g,compare(r.get(q.owner))]);
      const scopes=nativeStates.filter(y=>y[2].variants.length===1);
      const before=scopes.filter(y=>y[1]===null);
      const selected=before.length===1?before[0]:!before.length&&scopes.length===1?scopes[0]:null;
      for(const [j,g,v]of nativeStates){
        const close=v.variants.filter(t=>Math.abs(Math.abs(x)-t[0])<=E);
        if(close.length)known.push([j,g,close.map(t=>[t[1],Math.abs(Math.abs(x)-t[0])])]);
      }
      let exact=false,against=null;
      if(selected){
        const [j,g,v]=selected;
        const [n,facePairs]=v.variants[0];
        exact=Math.abs(x)===n;
        against=[j,g,facePairs,Math.abs(Math.abs(x)-n),Number(x===n),controls.filter(y=>Number.isFinite(y)&&Math.abs(Math.abs(y)-n)<=E).length];
      }
      bump('targets');bump('nativeScope',+Boolean(states.length));bump('nativePlanes',+Boolean(nativeStates.length));
      bump('knownPositiveSeparation',+Boolean(nativeStates.some(q=>q[2].pairs>0)));
      bump('scannedNativeMatches',+Boolean(known.length));bump('selectedBeforeValue',+Boolean(selected));
      bump('selectedMatch',+(against!==null&&against[3]<=E));bump('selectedExact',+exact);
      bump('selectedShifted',+(against!==null&&against.at(-1)>0));
      rows.push([q.h,q.i,q.c,q.l,q.v,q.owner,q.kind,nativeStates.length,known,against,exact]);
    }
  }
}
if(wanted.size)throw Error('fixture missing');
rows.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[3]-b[3]);
console.log(JSON.stringify({counts,rows},null,1));
