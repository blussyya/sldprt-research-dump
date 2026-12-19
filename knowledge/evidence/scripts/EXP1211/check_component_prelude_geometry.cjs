'use strict';

const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof,scripts]=process.argv.slice(2).map(p=>path.resolve(p));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {delta}=require(scripts+'/EXP659/delta_with_forks.cjs');
const codec={inflateRaw:z.inflateRawSync,inflate:z.inflateSync};
const wanted=new Map(),counts={},rows=[];
const bump=(k,n=1)=>counts[k]=(counts[k]??0)+n;
const tol=1e-9;
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
  if(!wanted.has(q.file))wanted.set(q.file,new Map());
  const m=wanted.get(q.file);
  if(!m.has(q.stream))m.set(q.stream,[]);
  m.get(q.stream).push(q);
}
function geometry(nodes,owners){
  const N=new Map(nodes.map(n=>[n.index,n])),R=new Map();
  for(const n of nodes){
    if(n.type!==81)continue;
    const type=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
    if(type!=='FACE_ID_2001'&&type!=='EDGE_ID_2001')continue;
    const w=N.get(n.values.fields[2])?.values?.values,id=w?.[1],f=N.get(n.values.owner);
    if(!id||!owners.has(id)||!f)continue;
    if(!R.has(id))R.set(id,[]);
    const result=R.get(id),k=f.values.node_id??f.index;
    const add=(t,v)=>{if(Number.isFinite(v)&&Math.abs(v)>0)result.push([t,k,Math.abs(v)]);};
    if(type==='FACE_ID_2001'&&f.type===14){
      const s=N.get(f.values.surface);
      if(!s)continue;
      if(s.type===51||s.type===53)add('faceRadius',s.values.radius);
      if(s.type===54){add('torusMinor',s.values.minor_radius);add('torusMajor',s.values.major_radius);}
      if(s.type===52)add('coneReferenceRadius',s.values.radius);
    }else if(type==='EDGE_ID_2001'&&f.type===16){
      const c=N.get(f.values.curve);
      if(c?.name==='CIRCLE')add('circleRadius',c.values.radius);
      if(c?.name==='LINE'){
        const F=N.get(f.values.fin)?.values, B=N.get(F?.other)?.values;
        const get=p=>N.get(N.get(p?.vertex)?.values?.point)?.values?.pvec;
        const a=get(F),b=get(B);
        if(a&&b)add('lineLength',Math.hypot(...a.map((x,i)=>x-b[i])));
      }
    }
  }
  return R;
}
function extract(raw,M,i){
  const pieces=[];
  for(const [a,b,k,id,off]of M.spans){
    if(id!==i)continue;
    if(k==='deflate')pieces.push([0,z.inflateRawSync(raw.subarray(a,b))]);
    if(k==='stream'||k==='miniStream')pieces.push([off,raw.subarray(a,b)]);
  }
  return Buffer.concat(pieces.sort((a,b)=>a[0]-b[0]).map(x=>x[1]));
}
for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(file)||file.split(path.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(path.join(root,file)),h=createHash('sha256').update(raw).digest('hex'),batch=wanted.get(h);
  if(!batch)continue;wanted.delete(h);
  const map=JSON.parse(z.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw,codec);
  for(const [i,Q]of batch){
    const meta=map.streams.find(s=>s.id===i),name=meta.name,part=name.replace(/-ResolvedFeatures$/,'-Partition');
    const archive=S[part]??S[part.split('/').at(-1)]??(/^Config-0-ResolvedFeatures$/.test(name)?S.Partition:null);
    const b=extract(raw,map,i);
    if(b.length!==meta.n)throw Error('incomplete feature archive');
    const states=[],owners=new Set(Q.flatMap(q=>[q.earlierOwner,q.laterOwner]).filter(x=>x!==null));
    if(archive){
      const sections=P.sections(archive,0,codec).out;
      for(const [j,s]of sections.entries()){
        if(s.kind!=='partition')continue;
        const source=Buffer.from(s.body),parsed=XT.parse(source,true);
        if(parsed.error)continue;
        states.push([j,null,geometry(parsed.nodes,owners)]);
        if(sections[j+1]?.kind!=='deltas')continue;
        const r=[],d=delta(Buffer.from(sections[j+1].body),{bytes:source,parsed},XT,
                          (g,live)=>r.push([j,g.id,geometry([...live.values()],owners)]));
        if(!d.error&&!Object.keys(d.mismatch??{}).length)states.push(...r);
      }
    }
    for(const q of Q){
      const x=b.readDoubleLE(q.scalar),shifted=[-4,-2,2,4].map(k=>b.readDoubleLE(q.scalar+k));
      const sense={earlier:q.earlierOwner,later:q.laterOwner},r={...q,states:states.length,groups:{}};
      bump('records');bump('readable',+Boolean(states.length));
      for(const [side,id]of Object.entries(sense)){
        if(!id)continue;
        const results=new Set(),keyed=new Set(),hits=[],candidateStates=[];
        let controls=0,translation=0;
        for(const [p,k,G]of states){
          const geom=G.get(id)??[];
          if(geom.length)candidateStates.push([p,k]);
          const match=[];
          for(const [t,j,n]of geom){
            if(Math.abs(x-n)<=tol){
              const sig=t+':'+j;
              results.add(t);keyed.add(sig);match.push([t,j,Math.abs(x-n),x===n]);
            }
            controls+=shifted.filter(p=>Number.isFinite(p)&&Math.abs(p-n)<=tol).length;
            translation+=+(Math.abs(x+1e-6-n)<=tol);
          }
          if(match.length)hits.push([p,k,match]);
        }
        bump(side+'Record');
        bump(side+'Geometry',+Boolean(candidateStates.length));
        bump(side+'Any',+Boolean(results.size));
        bump(side+'UniqueNode',+(keyed.size===1));
        bump(side+'Exact',+hits.some(h=>h[2].some(f=>f[3])));
        bump(side+'Shifted',+Boolean(controls));bump(side+'Translated',+Boolean(translation));
        for(const k of results)bump(side+':'+k);
        r.groups[side]={candidateStates:candidateStates.length,hits,controls,translation};
      }
      rows.push(r);
    }
  }
}
if(wanted.size)throw Error('fixture missing');
rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.start-b.start);
console.log(JSON.stringify({counts,rows}));
