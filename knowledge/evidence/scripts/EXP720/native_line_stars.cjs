'use strict';
const fs=require('node:fs'), p=require('node:path'),{createHash}=require('node:crypto');
const [root,points,faces,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,L=Math.hypot;
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0), near=(a,b)=>L(...sub(a,b))<=T;
const W=new Map(),F=new Map(),seen=new Set(),counts={},out=[];
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
for(const r of JSON.parse(fs.readFileSync(points,'utf8')).rows){
 if(!W.has(r[0]))W.set(r[0],[]);
 W.get(r[0]).push(r);
}
for(const r of JSON.parse(fs.readFileSync(faces,'utf8')).rows)
 F.set(r.slice(0,5).join(':'),r[11]);
function segmentDistance(x,a,b){
 const q=sub(b,a), l=dot(q,q);
 if(l<=T*T)return L(...sub(x,a));
 const d=Math.max(0,Math.min(1,dot(sub(x,a),q)/l));
 return L(...sub(x,a.map((v,j)=>v+d*q[j])));
}
function lineContained(points,endpoints){
 return !near(...endpoints) && points.every(pt=>segmentDistance(pt,...endpoints)<=T);
}
function extractEdges(nodes){
 const N=new Map(nodes.map(x=>[x.index,x])),E=[];
 const allFaces=[],vertexFaces=new Map();
 for(const face of nodes.filter(x=>x.type===14)){
  const f=face.values,surface=N.get(f.surface);
  if(surface?.type!==50)continue;
  const plane=surface.values;
  const vertices=new Set();
  for(let lid=f.loop;lid;lid=N.get(lid).values.next){
   const first=N.get(lid).values.fin;
   if(!first)continue;
   let at=first;
   do{
    const fin=N.get(at).values;
    if(fin.vertex)vertices.add(fin.vertex);
    at=fin.forward;
   }while(at!==first);
  }
  const vec=[...vertices].map(index=>N.get(N.get(index).values.point).values.pvec);
  const row=[face.values.node_id,plane.pvec,plane.normal,vec];
  const fi=allFaces.push(row)-1;
  for(const v of vertices){
   if(!vertexFaces.has(v))vertexFaces.set(v,[]);
   vertexFaces.get(v).push(fi);
  }
 }
 for(const x of nodes.filter(x=>x.type===16)){
  const f=N.get(x.values.fin);
  const g=N.get(f?.values.other);
  if(!f||!g)continue;
  const get=f=>N.get(f.values.vertex);
  const [v,w]=[get(f),get(g)];
  if(!v||!w||v.values.owner!==w.values.owner)continue;
  const [av,bv]=[v,w].map(q=>N.get(q.values.point)?.values?.pvec);
  if(!av||!bv)continue;
  const cs=[f,g].map(q=>N.get(N.get(q.values.loop)?.values.face)?.values?.node_id??null);
  const curve=N.get(x.values.curve);
  const stars=[v,w].map(q=>(vertexFaces.get(q.index)??[]).map(i=>allFaces[i]));
  E.push([x.index,x.values.node_id,v.values.owner,[av,bv],cs,curve?.type,stars]);
 }
 return E;
}
function replay(all,name){
 const conf=name.replace(/-ResolvedFeatures$/,'-Partition');
 if(!all[conf])return [];
 const parts=sections(all[conf],0).out,result=[];
 for(const [j,s] of parts.entries()){
  if(s.kind!=='partition')continue;
  const base={bytes:Buffer.from(s.body),parsed:xt.parse(s.body,true)};
  if(base.parsed.error)continue;
  function read(stage,nodes){
   if(!nodes.some(x=>x.type===12)||topology({...base.parsed,nodes}).errors.length)return;
   const refs=new Map(nodes.map(x=>[x.index,x]));
   const vertices=nodes.filter(x=>x.type===18&&x.values.point).map(x=>[x.index,x.values.node_id,x.values.owner,refs.get(x.values.point)?.values?.pvec]);
   if(vertices.some(x=>!Array.isArray(x[3])))throw Error('missing vertex point');
   result.push([stage===null?'final':stage.header[4]?'fork':'main',stage?.id??null,vertices,nodes,base.parsed]);
  }
  read(null,base.parsed.nodes);
  const step=parts[j+1];
  if(step?.kind==='deltas'){
   const q=delta(Buffer.from(step.body),base,xt,(stage,live)=>read(stage,[...live.values()]));
   if(q.error||Object.keys(q.mismatch??{}).length)return [];
  }
 }
 return result;
}

for(const dir of ['test files original','test files new','test files online']){
 const a=p.join(root,dir);
 for(const rel of fs.readdirSync(a,{recursive:true}).sort()){
  if(!/\.sldprt$/i.test(rel)||rel.split(p.sep).includes('not-a-part'))continue;
  const bytes=fs.readFileSync(p.join(a,rel)),h=createHash('sha256').update(bytes).digest('hex');
  const wanted=W.get(h);
  if(!wanted||seen.has(h))continue;seen.add(h);
  const all=streams(bytes), cache=new Map();
  for(const [_,i,c,name,a,z,at,slot,end,u,v,plane,raw,naming,finish,points,o,R] of wanted){
   if(!cache.has(name))cache.set(name,replay(all,name).map(([phase,id,_,nodes])=>[phase,id,extractEdges(nodes)]));
   const states=cache.get(name);
   add('receivers');
   const stateScope=F.get([h.slice(0,8),i,c,a,z].join(':'))??[];
   add('verifiedSupportScope',Number(Boolean(stateScope.length)));
   const n=R.filter((_,j)=>j%3===2);
   const project=x=>{const q=dot(n,sub(x,o));return x.map((v,j)=>v-q*n[j]);};
   const shifted=points.map(x=>x.map((v,j)=>v+1e-6*n[j]));
   const exact=[],partial=[],projected=[],sources=[];
   for(const [phase,id,edges] of states){
    const relevant=stateScope.filter(w=>w[0]===phase&&w[1]===id);
    if(!relevant.length&&phase!=='final')continue;
    for(const [index,nid,body,endpoints,faces,curve,stars] of edges){
     if(curve!==30)continue;
     const row=[phase,id,index,nid,body,faces,raw===nid||raw===index];
     const support=relevant.some(w=>body===w[3]&&faces.includes(w[2]));
     const [pa,pb]=points,[ea,eb]=endpoints;
     if(near(pa,ea)&&near(pb,eb)||near(pa,eb)&&near(pb,ea)){
      exact.push([...row,support]);
      if(support)sources.push([phase,id,index,nid,body,faces,stars]);
     }
     if(lineContained(points,endpoints))partial.push([...row,support]);
     if(lineContained(points,endpoints.map(project)))projected.push([...row,support]);
     if(support&&lineContained(shifted,endpoints))add('shiftedNativeMatch');
    }
   }
   for(const [suffix,records] of [['Exact',exact],['Contained',partial],['Projected',projected]]){
    add('earlierSupport'+suffix,Number(records.some(x=>x[0]!=='final'&&x[7])));
    add('final'+suffix,Number(records.some(x=>x[0]==='final')));
    add('rawWord'+suffix,Number(records.some(x=>x[6])));
    add('distinctEarlierSupport'+suffix,Number(new Set(records.filter(x=>x[7]).map(x=>x[2])).size===1));
   }
   out.push([h.slice(0,8),i,c,at,end,plane,raw,slot,exact,partial,projected,sources]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
