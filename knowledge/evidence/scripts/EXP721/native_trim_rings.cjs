'use strict';
const fs=require('node:fs'), p=require('node:path'), Z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,points,faces,reader,maps]=process.argv.slice(2).map(x=>p.resolve(x));
const xt=require(p.join(reader,'src/parasolid/xt.js'));
const {streams,sections}=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9,L=Math.hypot;
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const near=(a,b)=>L(...sub(a,b))<=T;
const W=new Map(),F=new Map(),seen=new Set(),counts={},out=[];
const add=(k,n=1)=>{counts[k]=(counts[k]??0)+n;};

for(const r of JSON.parse(fs.readFileSync(points,'utf8')).edgeEnds){
 if(r[0]!=='embeddedEdges')continue;
 if(!W.has(r[1]))W.set(r[1],[]);
 W.get(r[1]).push(r);
}
for(const r of JSON.parse(fs.readFileSync(faces,'utf8')).rows){
 const key=r[0]+':'+r[2];
 if(!F.has(key))F.set(key,[]);
 F.get(key).push(r);
}
function orderedEdgeRing(parsed){
 const N=new Map(parsed.nodes.map(x=>[x.index,x])),F=parsed.nodes.filter(x=>x.type===14);
 if(F.length!==1)throw Error('embedded face count');
 const out=[];
 for(let l=F[0].values.loop;l;l=N.get(l).values.next){
  const start=N.get(l).values.fin;
  if(!start)throw Error('no embedded face FIN');
  let q=start;
  do{
   const curr=N.get(q).values, prev=N.get(curr.backward).values;
   const point=k=>N.get(N.get(k).values.point).values.pvec;
   out.push([curr.edge,[point(curr.vertex),point(prev.vertex)],N.get(curr.edge).values.node_id,q]);
   q=curr.forward;
  }while(q!==start);
 }
 return out;
}
function sameEnds(A,B){
 return near(A[0],B[0])&&near(A[1],B[1]) || near(A[0],B[1])&&near(A[1],B[0]);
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
  const bytes=fs.readFileSync(p.join(a,rel)),h=createHash('sha256').update(bytes).digest('hex'),d=h.slice(0,8);
  const wanted=W.get(d);
  if(!wanted||seen.has(h))continue;seen.add(h);
  const all=streams(bytes), cache=new Map();
  const map=JSON.parse(Z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz'))));
  for(const [_,d0,c,start,end,sketch,rows] of wanted){
   const options=[];
   for(const stream of map.streams.filter(q=>q.type==='Config-N-ResolvedFeatures')){
    const fmt=stream.parts.find(q=>q.mode==='frame'&&q.end===start+8);
    if(fmt)options.push([stream,fmt]);
   }
   if(options.length!==1){add('ambiguousFrame'); continue;}
   const [[stream,fmt]]=options,b=Buffer.from(all[stream.name]), points=F.get(d+':'+c)?.filter(r=>
    r[1]===stream.id&&r[4]<start&&end<r[8]);
   if(!points?.length){add('noExactSourceScope');continue;}
   const tail=Array.from({length:4},(_,j)=>b.readUInt32LE(end+16+4*j));
   const candidates=points[0][11];
   if(!points.every(q=>JSON.stringify(q[11])===JSON.stringify(candidates)))throw Error('scope mismatch');
   const compressed=Buffer.concat(fmt.chunks.map(([start,end])=>Z.inflateSync(b.subarray(start+8,end))));
   if(createHash('sha256').update(compressed).digest('hex')!==fmt.digest)throw Error('wrong embedded body');
   const emb=xt.parse(compressed,true);
   if(emb.error||topology(emb).errors.length)throw Error('invalid embedded topology');
   const ring=orderedEdgeRing(emb);
   add('tailCountMatches',Number(b.readUInt32LE(end+12)===ring.length));
   for(const [j,edge] of ring.entries()){
    add('tailEqualsEmbeddedEdgePointer',Number(tail[j]===edge[0]));
    add('tailEqualsEmbeddedEdgeId',Number(tail[j]===edge[2]));
    add('tailEqualsEmbeddedFinPointer',Number(tail[j]===edge[3]));
    add('tailEqualsOrdinalPlusTwo',Number(tail[j]===j+2));
   }
   if(!cache.has(stream.name))cache.set(stream.name,replay(all,stream.name).map(([phase,id,_,nodes])=>[phase,id,extractEdges(nodes)]));
   const states=cache.get(stream.name), matches=[];
   for(const [phase,state,edges] of states){
    for(const [_,__,faceId,body] of candidates.filter(q=>q[0]===phase&&q[1]===state)){
     const H=edges.filter(x=>x[2]===body&&x[4].includes(faceId));
     const join=ring.map(([e,ends])=> H.filter(native=>sameEnds(ends,native[3])).map(n=>[e,n[0],n[1],n[4],n[6]]));
     add('scopedStates');
     if(ring.length!==4||H.length!==4||!join.every(q=>q.length===1))continue;
     add('completeNativeTrim');
     matches.push([phase,state,faceId,body,join.map(q=>q[0])]);
    }
   }
   add('exactFrame');
   add('scopesWithEarlierTrim',Number(matches.some(q=>q[0]!=='final')));
   out.push([d,stream.id,c,start,end,points[0][8],ring.length,rows,matches,[tail,ring.map(e=>[e[0],e[2],e[3]])]]);
  }
 }
}
console.log(JSON.stringify({counts,rows:out.sort()},null,2));
