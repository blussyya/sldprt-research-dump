'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const [root,maps,reader,source]=process.argv.slice(2).map(x=>p.resolve(x));
const P=require(reader+'/src/parasolid/partition'),XT=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),G=require(reader+'/src/geom/eval');
const Q=JSON.parse(fs.readFileSync(source)).find(q=>q.code===18000);
const codec={inflate:z.inflateSync,inflateRaw:z.inflateRawSync};

function checked(q,axis,read,n){
 const {sub,dot,cross,norm,mul}=G;
 const U=axis.x,V=cross(axis.a,U),data=[];
 let prev=null,wraps=0;
 for(let j=0;j<=n;j++){
  const d=sub(read(j/n),axis.p),a=dot(d,axis.a);
  const t=Math.atan2(dot(d,V),dot(d,U));
  if(prev!==null&&t-prev>Math.PI)wraps--;
  if(prev!==null&&t-prev<-Math.PI)wraps++;
  prev=t;
  data.push([t+wraps*2*Math.PI,a,norm(sub(d,mul(axis.a,a)))]);
 }
 const first=data[0],last=data.at(-1);
 const turns=(last[0]-first[0])/(2*Math.PI),height=last[1]-first[1],radius=data.map(d=>d[2]);
 const residual=rise=>Math.max(...data.map(([t,h])=>Math.abs(h-first[1]-(t-first[0])*rise/(2*Math.PI))));
 return {turns,axialSpanMetres:height,radiusMetres:[Math.min(...radius),Math.max(...radius)],
  pitchResidualMetres:residual(q.pitchMetres),reversePitchResidualMetres:residual(-q.pitchMetres),
  largerPitchResidualMetres:residual(1.01*q.pitchMetres),smallerPitchResidualMetres:residual(.99*q.pitchMetres),
  turnExcess:Math.abs(turns)-q.turns,heightExcessMetres:Math.abs(height)-q.heightMetres};
}
let found=false;
for(const f of fs.readdirSync(root,{recursive:true})){
 if(!/\.sldprt$/i.test(f)||f.includes('not-a-part'))continue;
 const b=fs.readFileSync(p.join(root,f)),h=createHash('sha256').update(b).digest('hex');
 if(h!==Q.file)continue;
 const M=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),ss=P.streams(b,codec);
 const d=P.sections(ss[M.streams[Q.stream].name.replace(/-ResolvedFeatures$/,'-Partition')],0,codec).out;
 const v=d.findIndex(x=>x.kind==='partition');
 const X=XT.parse(Buffer.from(d[v].body),true),m=build(X),N=new Map(X.nodes.map(a=>[a.index,a]));
 assert(!X.error&&v===0);
 const faceBody=f=>N.get(f.values.shell||f.values.front_shell)?.values.body;
 const bodyByFace=new Map(),owned=[];
 for(const a of X.nodes){
  if(a.type===14){
   const id=a.values.node_id??a.index;
   assert(!bodyByFace.has(id));
   bodyByFace.set(id,faceBody(a));
  }
  if(a.type!==81||N.get(N.get(a.values.definition)?.values.identifier)?.values.string!=='FACE_ID_2001')continue;
  const f=N.get(a.values.owner),w=N.get(a.values.fields[2])?.values?.values;
  if(f?.type!==14||!w||w[0]!==46||w[1]!==Q.sweep)continue;
  owned.push([f.values.node_id??f.index,faceBody(f),Array.from(w).slice(4)]);
 }
 assert(owned.length===3&&new Set(owned.map(x=>x[1])).size===1);
 const body=owned[0][1],F=new Map(m.faces.map(x=>[x.id,x]));
 const axes=m.faces.filter(f=>f.surface.type==='cylinder'&&bodyByFace.get(f.id)===body);
 assert.equal(axes.length,1);
 const a=axes[0];
 const chartSamples=4000,edgeSamples=3200,seen=new Set(),edgeChecks=[],charts=[],omitted=[];
 for(const [id,_,words]of owned){
  const face=F.get(id),s=face.surface,[[u0,u1],[v0,v1]]=G.surfaceRange(s);
  assert(s.type==='bspline'&&s.du===1&&s.dv===2);
  const rails=[u0,.5*(u0+u1),u1].map(u=>checked(Q,a.surface,t=>G.surfaceEval(s,u,v0+(v1-v0)*t).p,chartSamples));
  charts.push({face:id,nativeWords:words,degrees:[s.du,s.dv],controlCounts:[s.ctrl.length,s.ctrl[0].length],rails});
  for(const e of face.loops.flatMap(l=>l.coedges)){
   if(seen.has(e.edge))continue;
   seen.add(e.edge);
   const c=m.edges.get(e.edge).curve,range=G.curveRange(c);
   const type=c.type==='trimmed'?c.basis.type:c.type;
   if(type==='intersection'||!range?.every(Number.isFinite)){omitted.push([e.edge,type]);continue;}
   const [lo,hi]=range;
   const values=checked(Q,a.surface,t=>G.curvePoint(c,lo+(hi-lo)*t),edgeSamples);
   edgeChecks.push({edge:e.edge,basis:type,...values});
  }
 }
 const helixEdges=edgeChecks.filter(e=>Math.abs(e.turns)>1);
 assert(helixEdges.length>=3);
 assert(charts.flatMap(c=>c.rails).every(r=>Math.abs(r.turnExcess-1)<1e-5&&r.pitchResidualMetres<7e-7));
 assert(helixEdges.every(r=>r.pitchResidualMetres<1.34e-6&&r.reversePitchResidualMetres>.01));
 console.log(JSON.stringify({file:h.slice(0,8),code:Q.code,helix:Q.helix,sweep:Q.sweep,body,axisFace:a.id,
  chartSamples:chartSamples+1,edgeSamples:edgeSamples+1,charts:charts.sort((x,y)=>x.face-y.face),
  evaluatedEdges:edgeChecks.sort((x,y)=>x.edge-y.edge),unevaluatedEdges:omitted.sort((a,b)=>a[0]-b[0])},null,1));
 found=true;break;
}
assert(found);
