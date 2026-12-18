'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,maps,reader,evidence]=process.argv.slice(2).map(x=>p.resolve(x));
const assert=require('node:assert/strict');
delete process.env.TRACE;
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{topology}=require(reader+'/src/parasolid/topology');
const {owner}=require('../EXP812/check_native_stop_fillet.cjs');
const T=1e-9;
const {delta}=require('../EXP659/delta_with_forks.cjs');
const {Reader,READ}=require('../EXP079/archive');
require('../EXP079/classes');
const dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const index=JSON.parse(fs.readFileSync(evidence));
function alternate(raw,map,id){
 const a=[];
 for(const [x,y,k,i,j] of map.spans){
  if(i!==id)continue;
  if(k==='stream'||k==='miniStream')a.push([j,raw.subarray(x,y)]);
  else if(k==='deflate')a.push([0,z.inflateRawSync(raw.subarray(x,y))]);
 }
 return Buffer.concat(a.sort((x,y)=>x[0]-y[0]).map(x=>x[1]));
}
const found=[];
for(const name of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(name))continue;
 const raw=fs.readFileSync(p.join(root,name)),h=createHash('sha256').update(raw).digest('hex');
 const rows=index.filter(r=>h===r.file);if(!rows.length)continue;
 const m=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),S=P.streams(raw);
 for(const rec of rows){
  const M=m.streams[rec.stream],b=Buffer.from(S[M.name]),a=rec.arc;
  const head=6+b.readUInt16LE(a+4),w=a+head;
  assert.equal(b.toString('ascii',a+6,w),'moArcBackedUpData_c');
  assert.equal(m.version,rec.version);
  assert(alternate(raw,m,rec.stream).equals(b));
  const tag=b.readUInt16LE(w),r=new Reader(b,60000,{[tag&0x7fff]:'moPointBackedUpData_c'});
  r.p=w;r.saveCode=m.version;r.legacy=m.version<9000;
  try{
   const x={};READ.moArcBackedUpData_c(r,x);
   const pv=x.p?.p,qv=x.p?.next?.p,cv=x.centre?.p;
   const all=!!(pv&&qv&&cv&&[pv,qv,cv].every(C=>C.every(Number.isFinite)));
   assert(all&&dist(pv,cv)>T&&Math.abs(dist(pv,cv)-dist(qv,cv))<=T);
   assert.equal(x.p.at,w);
   assert.equal(x.p.next.at,w+26);
   assert.equal(x.centre.at,x.p.end);
   assert.equal(x.p.next.next,null);
   assert.equal(x.centre.next,null);
   const fields=[[a,w,'arcClass']];
   for(const q of [x.p,x.p.next,x.centre]){
    assert.equal(b.readUInt16LE(q.at),tag);
    fields.push([q.at,q.at+2,'pointClassTag'],[q.at+2,q.at+26,'pointMetres']);
    const t=q.next?.end??q.at+28;
    if(!q.next)fields.push([q.at+26,q.at+28,'nullNext']);
    fields.push([t,t+4,'pointWordUnknown'],[t+4,q.end,'pointLabel']);
   }
   fields.push([x.centre.end,x.centre.end+7,'arcTailUnknown'],[x.centre.end+7,r.p,'arcLabel']);
   fields.sort((a,b)=>a[0]-b[0]);
   assert(fields.every(([a,z],i)=>a===(i?fields[i-1][1]:rec.arc)&&z>a));
   assert.equal(fields.at(-1)[1],r.p);
   const nativeKey=M.name.replace(/-ResolvedFeatures$/,'-Partition'),frame=S[nativeKey],hits=[];
   let nativeKnown=false,nativeCircles=0;
   const history={visited:0,noFaceStates:0,topologyFailures:0,nativeBuildFailures:0,replayClosureFailures:0};
   if(all&&frame){
    const blocks=P.sections(frame,0).out;
    const ru=dist(pv,cv),rv=dist(qv,cv);
    const offset=(p,q)=>p.map((v,i)=>v-q[i]);
    const dot=(p,n)=>p.reduce((x,y,i)=>x+y*n[i],0);
    const cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
    const scale=(u,k)=>u.map(x=>x*k),plus=(u,v)=>u.map((x,i)=>x+v[i]);
    const tau=2*Math.PI;
    const mod=(x)=>((x%tau)+tau)%tau;
    const split=(a,b)=>a<=b?[[a,b]]:[[0,b],[a,tau]];
    const mergedLength=spans=>{
     const h=spans.sort((a,b)=>a[0]-b[0]);let end=0,total=0;
     for(const [a,b]of h){if(b>end)total+=b-Math.max(a,end);end=Math.max(b,end);}
     return total;
    };
    const seen=new Set();
    let closest=null;
    function check(q,stage){
     if(!q||q.error||!q.nodes.some(n=>n.type===12)){history.noFaceStates++;return;}
     if(topology(q).errors.length){history.topologyFailures++;return;}
     let model;try{model=build(q);}catch{history.nativeBuildFailures++;return;}
     nativeKnown=true;history.visited++;
     const attrs=owner(q),matched=[],ranges=[];
     let commonN=null,arcStart=null,bpAngle=null;
     for(const E of model.edges.values()){
      let C=E.curve;while(C?.type==='trimmed')C=C.basis;
      if(C?.type!=='circle')continue;
      nativeCircles++;
      const dc=dist(C.c,cv),dr=Math.max(Math.abs(C.r-ru),Math.abs(C.r-rv));
      const ortho=Math.max(...[pv,qv].map(x=>Math.abs(dot(offset(x,C.c),C.n))));
      const er=Math.max(dc,dr,ortho);
      if(closest===null||er<closest)closest=er;
      if(er>T)continue;
      if(!commonN){commonN=C.n;arcStart=scale(offset(pv,cv),1/ru);
       bpAngle=mod(Math.atan2(dot(commonN,cross(arcStart,offset(qv,cv))),dot(arcStart,offset(qv,cv))));}
      if(Math.abs(dot(C.n,commonN))<1-1e-10)continue;
      const V=(E.v??[]).filter(Boolean).map(id=>model.vertices.get(id)?.p).filter(Boolean);
      const exactTrim=V.length===2&&((dist(V[0],pv)<=T&&dist(V[1],qv)<=T)||(dist(V[1],pv)<=T&&dist(V[0],qv)<=T));
      const fullNative=V.length===0||V.length===2&&dist(V[0],V[1])<=T;
      if(fullNative)ranges.push([0,tau]);
      else if(V.length===2){
       const Ang=V.map(v=>mod(Math.atan2(dot(commonN,cross(arcStart,offset(v,C.c))),dot(arcStart,offset(v,C.c)))));
       const oriented=(dot(C.n,commonN)>0)===E.sameSense;
       ranges.push(...split(...(oriented?Ang:[Ang[1],Ang[0]])));
      }
      const F=model.faces.filter(f=>f.loops.some(L=>L.coedges.some(w=>w.edge===E.id)));
      matched.push({edge:E.id,loops:F.map(f=>f.id),owners:[...new Set(F.map(f=>attrs.get(f.body)?.LAST_BODY_MODIFYING_FEATURE_ID??null))],
       exactTrim,fullNative,centerErrorMetres:dc,radiusErrorMetres:dr,planeErrorMetres:ortho,
       wrongCenterShift1um:dist(C.c,plus(cv,scale(C.n,1e-6)))<=T});
     }
     if(matched.length){
      const extent=mergedLength(ranges);
      hits.push({stage,matched,fullCoverage:tau-extent<1e-8,coveredRadians:extent,
       backupEndpointAngleRadians:dist(pv,qv)<=T?null:bpAngle});
     }
    }
    for(const [i,X]of blocks.entries()){
     if(X.kind!=='partition'&&X.kind!=='plain')continue;
     const bytes=Buffer.from(X.body),q=XT.parse(bytes,true);
     check(q,'saved:'+i);
     if(blocks[i+1]?.kind==='deltas'){
      const replay=delta(Buffer.from(blocks[i+1].body),{bytes,parsed:q},XT,(g,live)=>{
       if(!seen.has(g.id)){seen.add(g.id);check({...q,nodes:[...live.values()]},g.id);}
      });
      if(replay.error||Object.keys(replay.mismatch??{}).length)history.replayClosureFailures++;
     }
    }
   }
   found.push({file:h,stream:rec.stream,version:rec.version,arc:a,end:r.p,nativeKnown,nativeCircles,history,hits,
     radiusResidualMetres:Math.abs(dist(pv,cv)-dist(qv,cv)),distinctEnds:dist(pv,qv)>T,fields});
  }catch(e){
   throw Error('arc at '+a+' did not pass the literal layout check: '+e.constructor.name);
  }
 }
}
assert.equal(found.length,index.length);
console.log(JSON.stringify(found.sort((a,b)=>a.file.localeCompare(b.file)||a.stream-b.stream||a.arc-b.arc),null,2));
