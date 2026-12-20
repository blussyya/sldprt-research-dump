'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const [R,S,ROOT,SC]=process.argv.slice(2).map(x=>p.resolve(x));
const L=require(S+'/EXP1284/native_selection.cjs').library(R,S);
const O=require(R+'/src/container/ole'),Z=require(R+'/src/container/modern');
const P=require(R+'/src/parasolid/partition'),X=require(R+'/src/parasolid/xt');
const {delta}=require(S+'/EXP659/delta_with_forks.cjs');
const W=new Map(),rows=[];
for(const q of JSON.parse(fs.readFileSync(SC)).rows){
 if(!W.has(q.file))W.set(q.file,[]);
 W.get(q.file).push(q);
}
const sha=b=>createHash('sha256').update(b).digest('hex');
const txt=v=>Array.isArray(v)?v.join(''):v;
const bits=Buffer.alloc(8), fractionMask=(1n<<52n)-1n;
function raw(x){
 bits.writeDoubleLE(x);
 const bits64=bits.readBigUInt64LE(),e=Number((bits64>>52n)&2047n);
 const n=e?((bits64&fractionMask)|(1n<<52n))<<BigInt(e-1):(bits64&fractionMask);
 return bits64>>63n?-n:n;
}
const vector=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x,raw):null;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((z,x,i)=>z+x*b[i],0n);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const zero=a=>a.every(x=>x===0n);
const sign=x=>x>0n?1:x<0n?-1:0;
function lineWitness(c,a,b,v1,v2,N,f1,f2,body,owner){
 const d=vector(c.values.direction),origin=vector(c.values.pvec);
 const end=vector(N.get(v1?.values.point)?.values.pvec),start=vector(N.get(v2?.values.point)?.values.pvec);
 if(!d||!origin||!start||!end||zero(d))return null;
 if(a.values.sense!=='+'||b.values.sense!=='-'||v1.values.owner!==body||v2.values.owner!==body||owner!==body)return null;
 const endpointExact=[start,end].map(x=>zero(cross(sub(x,origin),d)));
 const pl=N.get(v2.values.point).values.pvec,pr=N.get(v1.values.point).values.pvec, L=c.values.direction;
 const dist=x=>{const q=x.map((v,i)=>v-c.values.pvec[i]);return Math.hypot(q[1]*L[2]-q[2]*L[1],q[2]*L[0]-q[0]*L[2],q[0]*L[1]-q[1]*L[0])/Math.hypot(...L);};
 const endpointResidualMetres=[pl,pr].map((x,i)=>endpointExact[i]?0:dist(x));
 const rawRange=sign(dot(sub(end,start),d));
 const curveSense=c.values.sense==='+'?1:c.values.sense==='-'?-1:0;
 const faceSupports=[f1,f2].map(f=>{
  const s=N.get(f.values.surface);
  const p=vector(s?.values.pvec);
  if(s?.name==='PLANE'&&p){
   const n=vector(s.values.normal);
   if(n&&!zero(n)){
    const at=dot(n,sub(origin,p))===0n, parallel=dot(n,d)===0n;
    return ['PLANE',at&&parallel,at,parallel];
   }
  }else if(s?.name==='CYLINDER'&&p&&s.values.radius>0&&Number.isFinite(s.values.radius)){
   const n=vector(s.values.axis),r=raw(s.values.radius);
   if(n&&!zero(n)){
    const a=cross(sub(origin,p),n);
    return ['CYLINDER',zero(cross(n,d))&&dot(a,a)===r*r*dot(n,n)];
   }
  }
  return [s?.name??null,null];
 });
 return {endpointExact,endpointResidualMetres,rawRange,curveSense,directedRange:rawRange*curveSense,
         noAuxFin:!(a.values.curve||b.values.curve),faceSupports};
}
function view(nodes){
 const N=new Map(nodes.map(n=>[n.index,n])), E=new Map(),F=new Map();
 for(const attr of nodes){
  if(attr.type!==81)continue;
  const def=txt(N.get(N.get(attr.values.definition)?.values.identifier)?.values.string);
  if(!['EDGE_ID_2001','FACE_ID_2001'].includes(def))continue;
  const o=N.get(attr.values.owner), v=Array.from(N.get(attr.values.fields?.[2])?.values?.values??[]);
  if(o?.name!==(def==='EDGE_ID_2001'?'EDGE':'FACE')||v.length<5)continue;
  const key=JSON.stringify([v[1],v[2]>>>0,v[4]]);
  const table=o.name==='EDGE'?E:F;
  if(!table.has(key))table.set(key,[]);
  const src={idx:o.index,node:o.values.node_id,words:v};
  if(o.name==='EDGE'){
   const a=N.get(o.values.fin), b=N.get(a?.values.other);
   const va=N.get(a?.values.vertex),vb=N.get(b?.values.vertex);
   const la=N.get(a?.values.loop),lb=N.get(b?.values.loop);
   const sameside=a?.values.sense===b?.values.sense;
   const finite=va?.name==='VERTEX'&&vb?.name==='VERTEX'&&va.index!==vb.index
      &&N.get(va.values.point)?.name==='POINT'&&N.get(vb.values.point)?.name==='POINT';
   const reciprocal=a?.name==='FIN'&&b?.name==='FIN'&&a.index!==b.index&&!sameside
      &&a.values.other===b.index&&b.values.other===a.index&&a.values.edge===o.index&&b.values.edge===o.index
      &&la?.name==='LOOP'&&lb?.name==='LOOP';
   const c=N.get(o.values.curve),s=N.get(c?.values.basis_curve??c?.values.curve);
   Object.assign(src,{finite,reciprocal,type:c?.name??null,basis:s?.name??null,fin:[a?.index??null,b?.index??null]});
  }
  table.get(key).push(src);
 }
 return {E,F,N};
}
for(const f of fs.readdirSync(ROOT,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(f)||f.split(p.sep).includes('not-a-part'))continue;
 const raw=fs.readFileSync(p.join(ROOT,f)),h=sha(raw);
 if(!W.has(h))continue;
 const pending=W.get(h),A=L.archive(raw);W.delete(h);
 const compared=new Set();
 const directory=A.ole?O.read(raw).entries.filter(x=>x.type===2):Z.readDirectory(raw);
 const index=new Map(directory.map((entry,i)=>[entry.name,i]));
 for(const [n,E]of A.by){
  const match=/^(?:Contents\/)?Config-(\d+)-ResolvedFeatures$/i.exec(n);
  if(!match)continue;
  const b=A.ole?Buffer.from(O.read(raw).stream(E)):z.inflateRawSync(raw.subarray(E.dataStart,E.dataStart+E.compSize),{maxOutputLength:E.size});
  if(!A.ole){assert.equal(b.length,E.size);assert.equal(Z.crc32(b),E.crc);}
  const hash=sha(b),cfg=Number(match[1]),batch=pending.filter(q=>q.rfSHA256===hash&&q.stream===index.get(n));
  if(!batch.length)continue;
  for(const q of batch){assert(!compared.has(q));compared.add(q);}
  const sec=A.exact('Config-'+cfg+'-Partition')??(cfg===0?A.exact('Partition'):null);
  if(!sec){for(const q of batch)rows.push({...q,config:cfg,reason:'missing partition'});continue;}
  const r=P.sections(A.read(sec),0,{inflate:z.inflateSync,inflateRaw:z.inflateRawSync});
  if(r.error){for(const q of batch)rows.push({...q,config:cfg,reason:'partition sections refused'});continue;}
  const all=[],fail=[];
  for(const [i,s] of r.out.entries()){
   if(s.kind!=='partition')continue;
   const bytes=Buffer.from(s.body),base=X.parse(bytes,true);
   if(base.error||!base.terminated||base.consumed!==base.total){fail.push([i,'parse']);continue;}
   const temporary=[['base',base.nodes]];
   if(r.out[i+1]?.kind==='deltas'){
    const D=delta(Buffer.from(r.out[i+1].body),{bytes,parsed:base},X,(g,N)=>temporary.push([g.id,[...N.values()]]));
    if(D.error||Object.keys(D.mismatch??{}).length){fail.push([i,'replay']);continue;}
   }
   for(const [j,nodes]of temporary){
    const lines=view(nodes,base);
    if(lines)all.push([i,j,lines]);else fail.push([i,j,'topology']);
   }
  }
  for(const q of batch){
   const controls=[],pair=[],states=[];
   const t=q.record+8;
   const read=(x)=>JSON.stringify([b.readUInt32LE(x),b.readUInt32LE(x+4),b.readUInt32LE(x+8)]);
   const guard=x=>b.readUInt16LE(x)>=0x8000&&b.readUInt16LE(x)<0xffff
                    &&!b.readUInt16LE(x+2)&&b.readUInt16LE(x+4)>=0x8000&&b.readUInt16LE(x+4)<0xffff
                    &&b.readUInt16LE(x+6)>0&&b.readUInt16LE(x+6)<0x7fff;
   const pairGuard=q.kind==='moCircleRef_w'&&guard(q.record+28)&&guard(q.record+52)&&guard(q.record+76)
                   &&b.subarray(q.record+28,q.record+52).equals(b.subarray(q.record+52,q.record+76))
                   &&b.subarray(q.record+28,q.record+52).equals(b.subarray(q.record+76,q.record+100));
   const alternatives=q.kind==='moCircleRef_w'?(pairGuard?[28]:[]):[20,24,28,44].filter(x=>guard(q.record+x));
   for(const [section,state,{E,F,N}] of all){
    for(const [d,e] of [[0,0],[-4,0],[-2,0],[2,0],[4,0],[0,-4],[0,-2],[0,2],[0,4]]){
     const key=read(t+d);
     if(!d&&!e){const er=E.get(key)??[],fr=F.get(key)??[];if(er.length||fr.length)states.push({section,state,er,fr});}
     else if(d) controls.push([d,(E.get(key)??[]).length,(F.get(key)??[]).length]);
     for(const spacing of alternatives){
     const p1=F.get(key)??[],p2=F.get(read(t+spacing+e))??[];
     const o1=new Set(p1.map(f=>f.idx)),o2=new Set(p2.map(f=>f.idx));
     if(!o1.size||!o2.size)continue;
     for(const x of N.values()){
      if(x.name!=='EDGE')continue;
      const a=N.get(x.values.fin),b=N.get(a?.values.other),l1=N.get(a?.values.loop),l2=N.get(b?.values.loop);
      if(a?.name!=='FIN'||b?.name!=='FIN'||a.values.other!==b.index||b.values.other!==a.index||a.values.edge!==x.index||b.values.edge!==x.index||a.values.sense===b.values.sense||l1?.name!=='LOOP'||l2?.name!=='LOOP')continue;
      const f1=N.get(l1.values.face),f2=N.get(l2.values.face);
      if(!f1||!f2||f1.index===f2.index||!((o1.has(f1.index)&&o2.has(f2.index))||(o2.has(f1.index)&&o1.has(f2.index))))continue;
      const s1=N.get(f1.values.shell)??N.get(f1.values.front_shell);
      const s2=N.get(f2.values.shell)??N.get(f2.values.front_shell);
      if(!s1?.values.body||s1.values.body!==s2?.values.body)continue;
      const v1=N.get(a.values.vertex),v2=N.get(b.values.vertex);
      const q1=N.get(v1?.values.point),q2=N.get(v2?.values.point);
      const p1=q1?.values.pvec,p2=q2?.values.pvec;
      const pointPair=v1?.name==='VERTEX'&&v2?.name==='VERTEX'&&q1?.name==='POINT'&&q2?.name==='POINT'&&p1?.length===3&&p2?.length===3;
      const finite=Boolean(pointPair&&v1.index!==v2.index&&p1.some((v,i)=>v!==p2[i]));
      const c=N.get(x.values.curve);
      pair.push({section,state,spacing,shift:[d,e],body:s1.values.body,edge:x.index,fin:[a.index,b.index],finite,
                 type:c?.name??null,vertexCount:Number(v1?.name==='VERTEX')+Number(v2?.name==='VERTEX'),
                 rawVertexIndices:[v1?.index??null,v2?.index??null],
                 line:c?.name==='LINE'&&finite?lineWitness(c,a,b,v1,v2,N,f1,f2,s1.values.body,x.values.owner):null,faces:[f1.index,f2.index]});
     }
     }
    }
   }
   rows.push({...q,config:cfg,statesRead:all.length,fail,states,pairGuard,pair,
               shiftedMatches:controls.reduce((a,x)=>a+x[1]+x[2],0)});

  }
 }
 for(const q of pending)if(!compared.has(q))rows.push({...q,reason:'exact RF archive not found'});
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.wrapper-b.wrapper)));
