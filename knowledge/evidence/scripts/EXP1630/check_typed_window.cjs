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
const asBits=x=>{
 if(!x?.length||!x.every(Number.isFinite))return null;
 const r=Buffer.alloc(8*x.length);
 x.forEach((v,i)=>r.writeDoubleLE(v,8*i));return r;
};
const vector=x=>x?.length===3&&x.every(Number.isFinite)?Array.from(x):null;
const bits=Buffer.alloc(8),mask=(1n<<52n)-1n;
function exact(x){
 bits.writeDoubleLE(x);
 const B=bits.readBigUInt64LE(),e=Number((B>>52n)&2047n),m=B&mask;
 const a=e?(m|(1n<<52n))<<BigInt(e-1):m;
 return B>>63n?-a:a;
}
function dot(a,b){return a.reduce((acc,x,i)=>acc+x*b[i],0n);}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dyadic=x=>x.map(exact),zero=v=>v.every(x=>!x);
const releases=new Set([4100,4400,4700,5000,6000,6500,7000,8000,9000,10000,11000,12000,13000,14000,15000,16000,17000,18000,19000]);
function window(b,q){
 const guardAt=[];
 for(let x=q.record+145;x<q.record+260&&x+90<b.length;x++){
  if(b.readInt32LE(x)!==-12345||b.readInt32LE(x+4)!==-12345)continue;
  if(x>=4&&b.readInt32LE(x-4)===-12345)continue;
  const n=b.readInt32LE(x+8)===-12345?3:2,r=x+4*n+4;
  if(b.readUInt32LE(r-4)!==0||!releases.has(b.readUInt32LE(r))||b.readUInt32LE(r)>q.code)continue;
  if(b.readUInt32LE(r+4)||b.readUInt32LE(r+8)||b.readUInt32LE(r+12))continue;
  const prelude=b.readUInt32LE(r+16);
  if(prelude!==0&&prelude!==0xffffffff)continue;
  if(prelude===0xffffffff&&(b.readUInt32LE(r+20)||b.readUInt32LE(r+24)))continue;
  for(const k of prelude===0xffffffff?[36]:[28,32]){
   if(k===32&&b.readUInt32LE(r+20))continue;
   const p=r+k,len=b.readDoubleLE(p-8);
   const xyz=[0,8,16].map(o=>b.readDoubleLE(p+o));
   const dir=[24,32,40].map(o=>b.readDoubleLE(p+o));
   if(!(len>1e-7&&len<1000)||!xyz.every(Number.isFinite)||!dir.every(Number.isFinite))continue;
   if(xyz.every(t=>t===0)||xyz.some(t=>Math.abs(t)>1000))continue;
   if(Math.abs(Math.hypot(...dir)-1)>1e-12)continue;
   guardAt.push({pointAt:p,releaseAt:r,sentinelAt:x,sentinels:n,advance:k,release:b.readUInt32LE(r),len,xyz,dir});
  }
 }
 return guardAt;
}
function compareTyped(w,points,c,d=0){
 const p=w.pointAt+d;
 const a=asBits(points[0]),b=asBits(points[1]);
 const toward=c?.name==='LINE'?vector(c.values.direction):null;
 const same=[a,b].map(x=>Boolean(x&&x.equals(w.pointBits(p))));
 if(!points.every(Boolean))return {same};
 const v=dyadic(points[1]).map((x,i)=>x-dyadic(points[0])[i]),axis=toward?dyadic(toward):null;
 const unit=dyadic(w.dir),length=exact(w.len),signed=axis?dot(axis,unit):0n;
 const pointIsStart=same[0]&&!same[1], pointIsEnd=same[1]&&!same[0],scale=1n<<1074n;
 const span=pointIsStart?v:pointIsEnd?v.map(x=>-x):null;
 const step=span?span.every((u,i)=>u*scale===length*unit[i]):false;
 const reverse=span?span.every((u,i)=>-u*scale===length*unit[i]):false;
 const onLine=axis&&vector(c.values.pvec)?points.map(x=>zero(cross(dyadic(x).map((v,i)=>v-exact(c.values.pvec[i])),axis))):null;
 const metres=Math.hypot(...points[1].map((x,i)=>x-points[0][i]));
 return {same,onLine,step,reverse,lengthBits:Object.is(metres,w.len),lengthSquaredExact:dot(v,v)===length*length,
         lengthResidualMetres:Math.abs(metres-w.len),parallel:axis?zero(cross(axis,unit)):null,
         directionSign:axis?(signed>0n?1:signed<0n?-1:0):null};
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
  const all=[],fail=[];const primary=r.out.findIndex(s=>s.kind==='partition');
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
    if(lines)all.push([i,j,lines,new Map(L.bodies({nodes}).map(x=>[x.ptr,x.member]))]);else fail.push([i,j,'topology']);
   }
  }
  for(const q of batch){
   const controls=[],pair=[],states=[];
   const rf=b;
   const found=window(rf,q),w=found.length===1?{...found[0],pointBits:p=>rf.subarray(p,p+24)}:null;
   const t=q.record+8;
   const read=(x)=>JSON.stringify([b.readUInt32LE(x),b.readUInt32LE(x+4),b.readUInt32LE(x+8)]);
   const guard=x=>b.readUInt16LE(x)>=0x8000&&b.readUInt16LE(x)<0xffff
                    &&!b.readUInt16LE(x+2)&&b.readUInt16LE(x+4)>=0x8000&&b.readUInt16LE(x+4)<0xffff
                    &&b.readUInt16LE(x+6)>0&&b.readUInt16LE(x+6)<0x7fff;
   const pairGuard=q.kind==='moCircleRef_w'&&guard(q.record+28)&&guard(q.record+52)&&guard(q.record+76)
                   &&b.subarray(q.record+28,q.record+52).equals(b.subarray(q.record+52,q.record+76))
                   &&b.subarray(q.record+28,q.record+52).equals(b.subarray(q.record+76,q.record+100));
   const alternatives=q.kind==='moCircleRef_w'?(pairGuard?[28]:[]):[20,24,28,44].filter(x=>guard(q.record+x));
   for(const [section,state,{E,F,N},member] of all){
    for(const [d,e] of [[0,0]]){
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
      if(!s1?.values.body||s1.values.body!==s2?.values.body||N.get(s1.values.body)?.name!=='BODY'||x.values.owner!==s1.values.body)continue;
      const v1=N.get(a.values.vertex),v2=N.get(b.values.vertex);
      const q1=N.get(v1?.values.point),q2=N.get(v2?.values.point);
      const p1=q1?.values.pvec,p2=q2?.values.pvec;
      const pointPair=v1?.name==='VERTEX'&&v2?.name==='VERTEX'&&q1?.name==='POINT'&&q2?.name==='POINT'&&p1?.length===3&&p2?.length===3;
      const finite=Boolean(pointPair&&v1.index!==v2.index&&p1.some((v,i)=>v!==p2[i]));
      const c=N.get(x.values.curve);
      const points=[v2?.values.owner===s1.values.body?vector(p2):null,v1?.values.owner===s1.values.body?vector(p1):null];
      const geometry=c?.name==='LINE'?[vector(c.values.pvec),vector(c.values.direction),c.values.sense]:
        c?.name==='CIRCLE'?[vector(c.values.centre),vector(c.values.normal),vector(c.values.x_axis),c.values.radius,c.values.sense]:null;
      const nativeDigest=geometry&&sha(Buffer.from(JSON.stringify([geometry,points])));
      const measures=w?compareTyped(w,points,c):null;
      const offsets=[-4,-2,2,4];
      const shifts=w?offsets.filter(x=>compareTyped(w,points,c,x).same.some(Boolean)).length:null;
      const movedLength=w?offsets.map(x=>rf.readDoubleLE(w.pointAt-8+x)).filter(x=>x>0&&Number.isFinite(x))
        .filter(len=>compareTyped({...w,len},points,c).step).length:null;
      const movedDirection=w?offsets.map(x=>[24,32,40].map(y=>rf.readDoubleLE(w.pointAt+y+x)))
        .filter(dir=>dir.every(Number.isFinite)).filter(dir=>compareTyped({...w,dir},points,c).step).length:null;
      pair.push({section,state,primary:section===primary&&state==='base',member:member.get(s1.values.body),spacing,
                 body:s1.values.body,edge:x.index,fin:[a.index,b.index],finite,type:c?.name??null,nativeDigest,measures,shifts,movedLength,movedDirection});
     }
     }
    }
   }
   rows.push({...q,config:cfg,statesRead:all.length,fail,states,pairGuard,pair,windows:found.map(({pointAt,releaseAt,sentinelAt,sentinels,advance,release})=>({pointAt,releaseAt,sentinelAt,sentinels,advance,release})),
               shiftedMatches:controls.reduce((a,x)=>a+x[1]+x[2],0)});

  }
 }
 for(const q of pending)if(!compared.has(q))rows.push({...q,reason:'exact RF archive not found'});
}
assert.equal(W.size,0);
console.log(JSON.stringify(rows.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.wrapper-b.wrapper)));
