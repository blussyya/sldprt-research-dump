'use strict';
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),crypto=require('node:crypto');
const src=path.join(path.resolve(process.argv[2]),'src');
const P=require(path.join(src,'parasolid/partition')),N=require(path.join(src,'brep/native')),G=require(path.join(src,'geom/eval'));
const D=require(path.join(src,'display')),J=require(path.join(src,'brep/display-join')),R=require(path.join(src,'brep/procedural'));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const d=(a,b)=>Math.hypot(...a.map((q,k)=>q-b[k]));
const TAU=2*Math.PI;
function inverseBranches(s,p){
 const v=G.sub(p,s.c),x=G.dot(v,s.x),y=G.dot(v,G.cross(s.a,s.x)),h=G.dot(v,s.a),rho=Math.hypot(x,y),u=Math.atan2(y,x);
 const draft=[{u,v:Math.atan2(h,rho-s.R)},{u:u+Math.PI,v:Math.atan2(h,-rho-s.R)}];
 return draft.map((q,k)=>[d(G.surfaceEval(s,q.u,q.v).p,p),k,q]).sort((a,b)=>a[0]-b[0]);
}
const dataset=path.resolve(process.argv[3]),targets=JSON.parse(fs.readFileSync(process.argv[4])).rows.filter(r=>r.signs!=='ring control');
const paths=new Map(fs.readFileSync(path.join(dataset,'extract.tsv'),'utf8').trim().split('\n').map(x=>x.split('\t')).filter(([t])=>t==='parts').map(([,f,,h])=>[h,f]));
function compare(s,list){
 const data={points:list.length,negative:0,oldFits:0,newFits:0,negativeOldFails:0,maxOld:0,maxNew:0};
 for(const q of list){
  const old=G.surfaceInverse(s,q),r=d(G.surfaceEval(s,old.u,old.v).p,q);
  const [best]=inverseBranches(s,q);
  const bad=r>1e-7,hit=best[0]<=1e-7;
  data.negative+=hit&&best[1]===1;
  data.oldFits+=!bad;data.newFits+=hit;data.negativeOldFails+=hit&&bad&&best[1]===1;
  data.maxOld=Math.max(data.maxOld,r);data.maxNew=Math.max(data.maxNew,best[0]);
 }
 return data;
}
for(const sha of [...new Set(targets.map(r=>r.sha))].sort()){
 const raw=fs.readFileSync(path.join(dataset,'parts',paths.get(sha))),all=P.streams(raw,codec);
 const primary=P.extractPrimary(raw,all,codec),m=N.build(P.assemble(all,primary.name,codec,{}).parsed);
 const d=D.parseSLDPRT(raw,zlib.inflateRawSync,zlib.inflateSync).faces;
 const j=J.join(d,m);
 let resolved=null;
 try{resolved=R.resolve(m,{});}catch(e){}
 for(const t of targets.filter(q=>q.sha===sha)){
  const face=m.faces.find(f=>f.displayId===t.face&&f.surface.type==='torus');
  const s=face.surface,v=[];
  const expected=new Set(face.loops.flatMap(l=>l.coedges.map(c=>m.edges.get(c.edge)?.displayId).filter(Boolean)));
  const exact=d.map((f,i)=>[f,i]).filter(([f])=>{
   const v=new Set(f.edgeAnnotations.map(x=>x.id).filter(Boolean));
   return expected.size===v.size&&v.size>0&&[...expected].every(x=>v.has(x));
  });
  const direct=j.some(h=>h.face===face);
  let how=direct?'metadata':null;
  for(const [i,f] of d.entries()){
   const permit=(direct&&j[i].face===face)||(!direct&&exact.length===1&&exact[0][1]===i);
   if(!permit)continue;
   how=how??'unique-edge-set';
   for(let k=0;k<f.vertexCount;k++)v.push(Array.from(f.vertices.slice(3*k,3*k+3)));
  }
  const trim=[],edges=new Set(face.loops.flatMap(l=>l.coedges.map(c=>c.edge)));
  if(resolved)for(const eid of edges){
   const e=resolved.edges.get(eid),n=m.edges.get(eid);
   if(!e||!n||e.curve.type!==n.curve.type||!['line','circle','ellipse'].includes(e.curve.type))continue;
   for(let k=0;k<=40;k++)trim.push(G.curvePoint(e.curve,e.t0+(e.t1-e.t0)*k/40));
  }
  console.log(JSON.stringify({sha,face:t.face,sign:t.signs,join:how,edgeSetCandidates:exact.length,display:compare(s,v),nativeEdges:compare(s,trim)}));
 }
}
