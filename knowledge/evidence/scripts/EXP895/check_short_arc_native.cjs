'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader,input]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {Reader,READ}=require('../EXP079/archive'),{owner}=require('../EXP812/check_native_stop_fillet.cjs');
const {delta}=require('../EXP659/delta_with_forks.cjs'),{alternate}=require('./read_short_arc_backups.cjs');
require('../EXP079/classes');
delete process.env.TRACE;

const T=1e-9,tau=2*Math.PI;
const dist=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(u,v)=>u.reduce((a,x,i)=>a+x*v[i],0);
const cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
const plus=(a,b)=>a.map((v,i)=>v+b[i]),scale=(u,k)=>u.map(x=>x*k);
const mod=x=>((x%tau)+tau)%tau;
const angle=(u,v,n)=>mod(Math.atan2(dot(n,cross(u,v)),dot(u,v)));
const bucket=r=>Math.round(r/T);

function merge(spans){
 let end=0,width=0;
 for(const [a,b]of spans.sort((a,b)=>a[0]-b[0])){
  if(b>end)width+=b-Math.max(a,end);
  end=Math.max(end,b);
 }
 return width;
}

function nativeScope(b,archive,results,sections){
 const C=new Map(),seen=new Set();
 for(const r of archive.rows){
  const q=new Reader(b,60000,{[archive.pointTag&0x7fff]:'moPointBackedUpData_c'}),x={};
  q.p=r.at+2;q.saveCode=archive.version;q.legacy=false;
  assert.equal(b.readUInt16LE(r.at),archive.shortTag);
  READ.moArcBackedUpData_c(q,x);
  assert.equal(q.p,r.end);
  const u=x.p.p,v=x.p.next.p,c=x.centre.p,radius=dist(u,c);
  assert(Math.abs(radius-dist(v,c))<=T);
  const d=bucket(radius),list=C.get(d)??[];
  list.push({offset:r.at,u,v,c,radius,distinct:r.distinctEnds});
  C.set(d,list);
  results.archiveRecords.push({at:r.at,distinct:r.distinctEnds,circleStateMatches:0,
    trimmedStateMatches:0,compositeTrimStateMatches:0,fullTurnStateMatches:0,maxErrorMetres:0,firstWitness:null});
 }
 const stats=new Map(results.archiveRecords.map(r=>[r.at,r]));
 function visit(phase,q){
  if(!q||q.error||!q.nodes.some(n=>n.type===12)){results.noFaceStates++;return;}
  if(topology(q).errors.length){results.topologyFailures++;return;}
  let M;
  try{M=build(q);}catch(_){results.nativeBuildFailures++;return;}
  results.visited++;
  const H=new Map(),attrs=owner(q);
  for(const e of M.edges.values()){
   let S=e.curve;while(S?.type==='trimmed')S=S.basis;
   if(S?.type!=='circle')continue;
   const key=bucket(S.r);
   for(const k of [key-1,key,key+1])for(const c of C.get(k)??[]){
    const dc=dist(S.c,c.c),dr=Math.abs(S.r-c.radius);
    if(dc>T||dr>T||Math.abs(dist(c.v,c.c)-S.r)>T)continue;
    const dis=Math.max(Math.abs(dot(sub(c.u,S.c),S.n)),Math.abs(dot(sub(c.v,S.c),S.n)));
    if(dis>T)continue;
    const record=H.get(c.offset)??{segments:[],native:[],exactTrim:false,error:0,normal:S.n,distinct:c.distinct,ends:[false,false],backupAngle:angle(sub(c.u,c.c),sub(c.v,c.c),S.n)};
    if(Math.abs(dot(S.n,record.normal))<1-1e-12)continue;
    assert(dist(S.c,plus(c.c,scale(S.n,1e-6)))>T);
    const v=(e.v??[]).filter(Boolean).map(id=>M.vertices.get(id)?.p).filter(Boolean);
    const exact=v.length===2&&(dist(v[0],c.u)<=T&&dist(v[1],c.v)<=T||dist(v[1],c.u)<=T&&dist(v[0],c.v)<=T);
    record.ends[0]||=v.some(x=>dist(x,c.u)<=T);
    record.ends[1]||=v.some(x=>dist(x,c.v)<=T);
    const full=v.length===0||v.length===2&&dist(v[0],v[1])<=T;
    const base=sub(c.u,c.c);
    if(full)record.segments.push([0,tau]);
    else if(v.length===2){
     let [a,b]=v.map(x=>angle(base,sub(x,S.c),record.normal));
     if((dot(S.n,record.normal)>0)!==e.sameSense)[a,b]=[b,a];
     if(a>b)record.segments.push([0,b],[a,tau]);else record.segments.push([a,b]);
    }
    const faces=M.faces.filter(f=>f.loops.some(L=>L.coedges.some(k=>k.edge===e.id)));
    const feature=[...new Set(faces.map(f=>attrs.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID??null))];
    record.native.push([e.id,feature]);record.exactTrim||=exact;
    record.error=Math.max(record.error,dc,dr,dis);
    H.set(c.offset,record);
   }
  }
  for(const [a,r]of H){
   const o=stats.get(a),span=merge(r.segments),closed=tau-span<1e-8;
   const overlap=(lo,hi)=>merge(r.segments.map(([a,b])=>[Math.max(a,lo),Math.min(b,hi)]).filter(([a,b])=>a<b));
   const right=r.backupAngle,left=tau-right;
   const composite=r.distinct&&!r.exactTrim&&!closed&&r.ends.every(Boolean)&&
    (Math.abs(span-right)<1e-8&&Math.abs(overlap(0,right)-right)<1e-8||
     Math.abs(span-left)<1e-8&&Math.abs(overlap(right,tau)-left)<1e-8);
   o.circleStateMatches++;
   o.trimmedStateMatches+=r.distinct&&r.exactTrim;
   o.compositeTrimStateMatches+=composite;
   o.fullTurnStateMatches+=!r.distinct&&closed;
   o.maxErrorMetres=Math.max(o.maxErrorMetres,r.error);
   const kind=r.distinct&&r.exactTrim?'exactTrim':composite?'compositeTrim':!r.distinct&&closed?'fullTurn':'circleOnly';
   if(!o.firstWitness||o.firstWitness.kind==='circleOnly'&&kind!=='circleOnly')
    o.firstWitness={phase,kind,coveredRadians:span,edges:r.native};
  }
 }
 for(const [i,s]of sections.entries()){
  if(s.kind!=='partition'&&s.kind!=='plain')continue;
  const bytes=Buffer.from(s.body),q=XT.parse(bytes,true);
  visit('saved:'+i,q);
  if(sections[i+1]?.kind==='deltas'){
   const replay=delta(Buffer.from(sections[i+1].body),{bytes,parsed:q},XT,(g,live)=>{
    if(!seen.has(g.id)){seen.add(g.id);visit(g.id,{...q,nodes:[...live.values()]});}
   });
   if(replay.error||Object.keys(replay.mismatch??{}).length)results.replayClosureFailures++;
  }
 }
}

const data=JSON.parse(input.endsWith('.xz')?execFileSync('xz',['-dc',input],{maxBuffer:8*1024*1024}):fs.readFileSync(input)).filter(r=>r.rows.length),out=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),file=createHash('sha256').update(raw).digest('hex');
 const wanted=data.filter(r=>r.file===file);if(!wanted.length)continue;
 const map=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,file+'.json.gz')))),S=P.streams(raw);
 for(const r of wanted){
  const k=map.streams[r.stream].name,b=Buffer.from(S[k]);
  assert(alternate(raw,map,r.stream).equals(b));
  const key=k.replace(/-ResolvedFeatures$/,'-Partition'),s=S[key];
  const outRow={file,version:r.version,stream:r.stream,archiveRecords:[],visited:0,noFaceStates:0,
    topologyFailures:0,nativeBuildFailures:0,replayClosureFailures:0,hasNativePartition:!!s};
  if(s)nativeScope(b,r,outRow,P.sections(s,0).out);
  out.push(outRow);
 }
}
assert.equal(out.length,data.length);
console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream),null,2));
