'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,proof]=process.argv.slice(2).map(x=>path.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt'),{build}=require(reader+'/src/brep/native');
const G=require(reader+'/src/geom/eval');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const W=new Map(),seen=new Set(),rows=[],counts={},TAU=2*Math.PI,E=1e-9;
const count=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};
const mod=v=>((v%TAU)+TAU)%TAU, len=v=>Math.hypot(...v);
const base=c=>c?.type==='trimmed'?base(c.basis):c;
for(const q of JSON.parse(fs.readFileSync(proof,'utf8')).rows){
 if(!W.has(q.file))W.set(q.file,new Map());
 const m=W.get(q.file);if(!m.has(q.stream))m.set(q.stream,[]);
 m.get(q.stream).push(q);
}
function unpack(V,Q){
 const nodes=V.nodes,N=new Map(nodes.map(n=>[n.index,n])),M=build(V), A=new Map(), owners=new Map();
 for(const n of nodes){
  if(n.type!==81)continue;
  const node=N.get(n.values.owner),s=N.get(N.get(n.values.definition)?.values.identifier)?.values.string;
  if(s==='LAST_BODY_MODIFYING_FEATURE_ID'&&node?.type===12){
   const w=n.values.fields.flatMap(v=>[...N.get(v)?.values.values??[]]);
   if(w.length===1)A.set(node.index,w[0]);
  }
  if(s==='FACE_ID_2001'&&node?.type===14){
   const d=N.get(n.values.fields[2])?.values.values;
   if(d?.length>=2&&Q.has(d[1]))owners.set(node.values.section_node_id??node.values.node_id??node.index,d[1]);
  }
 }
 const out=[];
 function box(faces,mode,owner,lid){
  const es=new Set(faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge))));
  if(!es.size)return;
  const vs=new Set([...es].flatMap(i=>M.edges.get(i)?.v??[]));
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  function grow(p){if(p&&p.every(Number.isFinite))p.forEach((v,j)=>{lo[j]=Math.min(lo[j],v);hi[j]=Math.max(hi[j],v);});}
  for(const i of vs)grow(M.vertices.get(i)?.p);
  function emit(k){
   const v=G.sub(hi,lo);
   if(v.every(Number.isFinite)&&Math.min(...v)>=0)out.push([mode,k,owner,lid,faces.length,lo.map((x,i)=>(x+hi[i])/2),len(v)]);
  }
  emit('vertices');
  let unknown=0;
  for(const i of es){
   const e=M.edges.get(i),c=base(e?.curve);
   if(c?.type==='line')continue;
   if(c?.type!=='circle'&&c?.type!=='ellipse'){unknown++;continue;}
   const Y=G.unit(G.cross(c.n,c.x)),r1=c.r??c.r1,r2=c.r??c.r2;
   const angle=p=>Math.atan2(G.dot(G.sub(p,c.c),Y)/r2,G.dot(G.sub(p,c.c),c.x)/r1);
   if(e.v?.some(x=>x==null||!M.vertices.has(x))){unknown++;continue;}
   const a=e.v?angle(M.vertices.get(e.v[e.sameSense?0:1]).p):0;
   let w=e.v?mod(angle(M.vertices.get(e.v[e.sameSense?1:0]).p)-a):TAU;
   if(e.v?.[0]===e.v?.[1])w=TAU;
   if(w<1e-12){unknown++;continue;}
   for(let j=0;j<3;j++){
    const t=Math.atan2(r2*Y[j],r1*c.x[j]),m=Math.hypot(r1*c.x[j],r2*Y[j]);
    if(mod(t-a)<=w+1e-12)hi[j]=Math.max(hi[j],c.c[j]+m);
    if(mod(t+Math.PI-a)<=w+1e-12)lo[j]=Math.min(lo[j],c.c[j]-m);
   }
  }
  if(!unknown&&faces.every(f=>['plane','cylinder','cone'].includes(f.surface?.type)))emit('boundedAnalyticEdges');
 }
 for(const bid of new Set(M.faces.map(f=>f.body))){
  const F=M.faces.filter(f=>f.body===bid);
  if(!F.length)continue;
  const mod=A.get(bid)??null;
  box(F,'wholeBody',mod,bid);
  for(const fid of Q){
   const f0=F.filter(f=>owners.get(f.displayId)===fid);
   if(f0.length)box(f0,'featureFaceSubset',fid,bid);
  }
 }
 return out;
}
for(const f of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(path.join(root,f)),h=createHash('sha256').update(raw).digest('hex'),Q=W.get(h);
 if(!Q||seen.has(h))continue;seen.add(h);
 const M=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,h+'.json.gz')))),S=P.streams(raw);
 for(const [i,R]of Q){
  const featureStream=M.streams.find(v=>v.id===i).name;
  const source=Buffer.from(S[featureStream]);
  const name=featureStream.replace(/-ResolvedFeatures$/,'-Partition');
  const B=S[name],states=[];
  if(B) {
   const K=new Set(R.flatMap(q=>[q.source,q.context])),X=P.sections(B,0).out;
   for(const [j,b]of X.entries()){
    if(b.kind!=='partition')continue;
    const bytes=Buffer.from(b.body),parsed=XT.parse(bytes,true);
    if(parsed.error)continue;
    states.push([j,null,unpack(parsed,K)]);
    if(X[j+1]?.kind!=='deltas')continue;
    const more=[];
    const o=delta(Buffer.from(X[j+1].body),{bytes,parsed},XT,(g,V)=>more.push([j,g.id,unpack({...parsed,nodes:[...V.values()]},K)]));
    if(!o.error&&!Object.keys(o.mismatch??{}).length)states.push(...more);
   }
  }
  for(const q of R){
   const {at:a,end:z,source:owner,context,kind,first:x,copy:y}=q;
   if(!source.subarray(x,x+32).equals(source.subarray(y,y+32)))throw Error('different copies');
   const c=[0,8,16].map(v=>source.readDoubleLE(x+v)),d=source.readDoubleLE(x+24);
   const all=states.flatMap(([p,g,V])=>V.map(([m,k,o,b,n,x,y])=>[p,g,m,k,o,b,n,len(G.sub(c,x)),Math.abs(d-y)]));
   const both=all.filter(q=>Math.max(...q.slice(-2))<=E);
   const own=all.filter(q=>q[4]===owner);
   const close=(A,j)=>[...A].sort((x,y)=>x[j]-y[j])[0]??null;
   count('rows');count('native',+Boolean(all.length)); count('owned',+Boolean(own.length));
   count('sameOwnedCenterAndDiagonal',+both.some(q=>q[4]===owner));
   count('anyCenterAndDiagonal',+Boolean(both.length));
   rows.push({file:h.slice(0,8),stream:i,at:a,end:z,owner,context,kind,first:x,copy:y,states:states.length,both,closestOwned:[close(own,7),close(own,8)],closestAny:[close(all,7),close(all,8)]});
  }
 }
}
if(seen.size!==W.size)throw Error('fixture missing');
console.log(JSON.stringify({counts,rows}));
