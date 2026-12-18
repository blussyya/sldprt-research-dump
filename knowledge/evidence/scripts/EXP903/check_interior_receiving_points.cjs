'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,poses,receiver,vertexEvidence]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {alternate}=require('../EXP895/read_short_arc_backups.cjs');
const read=x=>JSON.parse(x.endsWith('.xz')?execFileSync('xz',['-dc',x],{maxBuffer:8*1024*1024}):fs.readFileSync(x));
const T=1e-9,I=[[1,0,0],[0,1,0],[0,0,1]];
const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),sub=(a,b)=>a.map((x,i)=>x-b[i]),dist=(a,b)=>Math.hypot(...sub(a,b));
const tr=M=>[0,1,2].map(i=>M.map(x=>x[i])),v3=(b,a)=>[0,8,16].map(i=>b.readDoubleLE(a+i));
const key=x=>x.map(v=>Math.floor(v/T));
const named=['posed','oppositeSign','untransformed','transposed'];
const scope=JSON.parse(fs.readFileSync(poses)),sources=read(receiver).rows;
const prior=new Set(read(vertexEvidence).flatMap(r=>r.rows
 .filter(q=>q.matches.posed.states===0).map(q=>r.file+':'+r.stream+':'+q.archiveRecordId)));
const report={compared:0,nativeStates:0,posedLine:0,posedArc:0,posedEither:0,posedMidpoint:0,
 untransformedEither:0,oppositeEither:0,transposedEither:0,onlyPosed:0,uniqueSomewhere:0,
 topologyFails:0,buildFails:0,closureFails:0};
function cross(u,v){return [u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];}
const tau=2*Math.PI,mod=x=>((x%tau)+tau)%tau;
const angle=(u,v,n)=>mod(Math.atan2(dot(n,cross(u,v)),dot(u,v)));
function carrier(E,M){
 let C=E.curve;while(C?.type==='trimmed')C=C.basis;
 if(!['line','circle'].includes(C?.type))return null;
 const V=(E.v??[]).filter(Boolean).map(id=>M.vertices.get(id)?.p).filter(Boolean);
 if(C.type==='line'){
  if(V.length!==2)return null;
  const u=V[0],v=V[1],d=sub(v,u),l2=dot(d,d),L=Math.sqrt(l2);
  if(!(L>2*T)||!C.d||!C.p)return null;
  if(Math.abs(dot(d,C.d)/L)<1-1e-12)return null;
  for(const p of V){const w=sub(p,C.p),t=dot(w,C.d);if(Math.hypot(...w.map((x,i)=>x-t*C.d[i]))>T)return null;}
  return {kind:'line',u,v,d,l2,L,min:u.map((x,i)=>Math.min(x,v[i])-T),max:u.map((x,i)=>Math.max(x,v[i])+T)};
 }
 if(!(C.r>T))return null;
 const full=V.length===0||V.length===2&&dist(V[0],V[1])<=T;
 if(!full&&V.length!==2)return null;
 const w=full?null:sub(V[0],C.c),end=full?null:sub(V[1],C.c);
 const arc=full?tau:E.sameSense?angle(w,end,C.n):angle(end,w,C.n);
 return {kind:'arc',v:C.c,n:C.n,R:C.r,full,sense:E.sameSense,w,arc,
  min:C.c.map(x=>x-C.r-T),max:C.c.map(x=>x+C.r+T)};
}
function hit(q,C){
 for(let i=0;i<3;i++)if(q[i]<C.min[i]||q[i]>C.max[i])return null;
 if(C.kind==='line'){
  const w=sub(q,C.u),t=dot(w,C.d)/C.l2;
  if(!(t>T/C.L&&t<1-T/C.L))return null;
  if(Math.hypot(...w.map((x,i)=>x-t*C.d[i]))>T)return null;
  return {midpoint:dist(q,C.u.map((x,i)=>(x+C.v[i])/2))<=T};
 }
 const w=sub(q,C.v),o=dot(w,C.n);
 if(Math.abs(o)>T||Math.abs(Math.hypot(...w.map((x,i)=>x-o*C.n[i]))-C.R)>T)return null;
 if(C.full)return {midpoint:false};
 const a=C.sense?angle(C.w,w,C.n):angle(w,C.w,C.n),margin=T/C.R;
 return a>margin&&a<C.arc-margin?{midpoint:Math.abs(a-C.arc/2)*C.R<=T}:null;
}
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
 const W=scope.filter(w=>w.file===file&&w.poseGroups.length===1);if(!W.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 for(const i of new Set(W.map(w=>w.stream))){
  const k=map.streams[i].name,b=Buffer.from(S[k]),native=S[k.replace(/-ResolvedFeatures$/,'-Partition')];
  assert(alternate(raw,map,i).equals(b));
  assert(native);
  const blocks=P.sections(native,0).out,rows=[];
  for(const w of W.filter(x=>x.stream===i)){
   const [a,x,kind,id,flag]=w.poseGroups[0][0],t=v3(b,x),M=flag?[0,1,2].map(j=>v3(b,x-72+24*j)):I;
   if(kind!=='LWDATA')assert(dist(M.map(v=>-dot(v,t)),v3(b,a+2))<=1e-12);
   for(const record of w.arcOffsets){
    if(!prior.has(file+':'+i+':'+record))continue;
    const C=sources.find(q=>q.archiveRecordId===record&&q.file===file&&q.stream===i),p0=v3(b,C.coordinateAt);
    const variants=[M.map(r=>dot(r,sub(p0,t))),M.map(r=>dot(r,p0.map((q,j)=>q+t[j]))),p0,tr(M).map(r=>dot(r,sub(p0,t)))];
    rows.push({variants,line:false,arc:false,midpoint:false,matches:[false,false,false,false],unique:false});
   }
  }
  if(!rows.length)continue;
  report.compared+=rows.length;
  const seen=new Set();
  function visit(state,parsed){
   if(parsed.error||!parsed.nodes.some(x=>x.type===12))return;
   if(topology(parsed).errors.length){report.topologyFails++;return;}
   let M;try{M=build(parsed);}catch{report.buildFails++;return;}
   report.nativeStates++;
   const C=[...M.edges.values()].map(e=>carrier(e,M)).filter(Boolean);
   for(const r of rows){
    let n=0;
    for(let j=0;j<r.variants.length;j++){
     for(const q of C){
      const h=hit(r.variants[j],q);if(!h)continue;
      r.matches[j]=true;
      if(j===0){n++;r.line||=q.kind==='line';r.arc||=q.kind==='arc';r.midpoint||=h.midpoint;}
     }
    }
    if(n===1)r.unique=true;
   }
  }
  for(const [j,x]of blocks.entries()){
   if(!['partition','plain'].includes(x.kind))continue;
   const bytes=Buffer.from(x.body),q=XT.parse(bytes,true);visit('saved:'+j,q);
   if(blocks[j+1]?.kind==='deltas'){
    const d=delta(Buffer.from(blocks[j+1].body),{bytes,parsed:q},XT,(g,live)=>{
     if(!seen.has(g.id)){seen.add(g.id);visit(g.id,{...q,nodes:[...live.values()]});}
    });
    if(d.error||Object.keys(d.mismatch??{}).length)report.closureFails++;
   }
  }
  for(const r of rows){
   report.posedLine+=r.line;report.posedArc+=r.arc;report.posedEither+=r.matches[0];
   report.posedMidpoint+=r.midpoint;report.oppositeEither+=r.matches[1];
   report.untransformedEither+=r.matches[2];report.transposedEither+=r.matches[3];
   report.onlyPosed+=r.matches[0]&&!r.matches.slice(1).some(Boolean);
   report.uniqueSomewhere+=r.unique;
  }
 }
}
assert.equal(report.compared,prior.size);
console.log(JSON.stringify(report,null,2));
