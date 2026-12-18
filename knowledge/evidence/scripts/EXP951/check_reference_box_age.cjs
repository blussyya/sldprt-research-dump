'use strict';
const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto'),ass=require('node:assert/strict');
const [root,maps,reader,report]=process.argv.slice(2).map(x=>p.resolve(x));
const {execFileSync}=require('node:child_process');
const P=require(p.join(reader,'src/parasolid/partition')),X=require(p.join(reader,'src/parasolid/xt')),
 {build}=require(p.join(reader,'src/brep/native')),G=require(p.join(reader,'src/geom/eval')),
 {edgePath}=require(p.join(reader,'src/brep/volume')),{delta}=require('../EXP659/delta_with_forks.cjs');
const b0=JSON.parse(execFileSync('xz',['-dc',report]));
const J=new Map(),T=1e-9;
for(const q of b0.rows.filter(q=>!q.admitted&&q.ordered)){
 if(!J.has(q.file))J.set(q.file,[]);
 J.get(q.file).push(q);
}
function envelope(M){
 const edges=new Set(M.faces.flatMap(f=>f.loops.flatMap(l=>l.coedges.map(c=>c.edge)))),
  points=[...new Set([...edges].flatMap(e=>M.edges.get(e)?.v??[]).filter(v=>M.vertices.has(v)))].map(v=>M.vertices.get(v).p);
 for(const id of edges){
  const e=M.edges.get(id);
  const k=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  if(k.type!=='circle'&&k.type!=='ellipse')continue;
  const {c,t0,t1}=edgePath(e,M.vertices);
  const [a,b]=[t0,t1].sort((x,y)=>x-y),Y=G.cross(c.n,c.x);
  if(!Number.isFinite(a+b)||b-a>4*Math.PI)continue;
  const v=c.type==='circle'?[c.r,c.r]:[c.r1,c.r2];
  for(let j=0;j<3;j++){
   const t=Math.atan2(Y[j]*v[1],c.x[j]*v[0]);
   for(let k=Math.ceil((a-t)/Math.PI);k<=Math.floor((b-t)/Math.PI);k++)points.push(G.curvePoint(c,t+k*Math.PI));
  }
 }
 for(const f of M.faces){
  const c=f.surface;
  if(f.loops.some(q=>q.coedges.length))continue;
  if(c.type==='sphere'||c.type==='torus'){
   for(let j=0;j<3;j++){
    const r=c.type==='sphere'?c.r:c.r+c.R*Math.sqrt(Math.max(0,1-c.a[j]*c.a[j]));
    for(const d of [r,-r])points.push(c.c.map((v,i)=>v+(i===j?d:0)));
   }
  }
 }
 if(!points.length)return null;
 const bounds=[0,1,2].map(j=>[Math.min(...points.map(v=>v[j])),Math.max(...points.map(v=>v[j]))]);
 const di=Math.hypot(...bounds.map(([a,b])=>b-a)),C=bounds.map(([a,b])=>(a+b)/2);
 return {bounds,di,C,surfaces:[...new Set(M.faces.map(f=>f.surface.type))].sort(),
         curves:[...new Set([...edges].map(id=>{const c=M.edges.get(id).curve;return (c.type==='trimmed'?c.basis:c).type;}))].sort()};
}
const out=[];
for(const d of ['new','online','original']){
 const f0=p.join(root,'test files '+d);
 for(const file of fs.readdirSync(f0,{recursive:true})){
  if(!/\.sldprt$/i.test(file)||file.split(p.sep).includes('not-a-part'))continue;
  const raw=fs.readFileSync(p.join(f0,file)),h=createHash('sha256').update(raw).digest('hex'),Q=J.get(h);
  if(!Q)continue;J.delete(h);
  const ix=JSON.parse(z.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))),A=P.streams(raw);
  const states=[];
  for(const k of Object.keys(A).filter(n=>/(^|\/)Config-\d+-Partition$/.test(n))){
   const S=P.sections(Buffer.from(A[k]),0).out,cfg=+k.match(/Config-(\d+)/)[1];
   for(const [j,q]of S.entries()){
    if(q.kind!=='partition')continue;
    const b=Buffer.from(q.body),n=X.parse(b,true);ass(!n.error);
    function test(v,id){
     const t=envelope(build(v));
     if(t)states.push({cfg,id,j,t});
    }
    test(n,'final');
    if(S[j+1]?.kind==='deltas'){
     const d=delta(Buffer.from(S[j+1].body),{bytes:b,parsed:n},X,(g,live)=>test({...n,nodes:[...live.values()]},g.id));
     ass(!d.error);
    }
   }
  }
  for(const row of Q){
   const name=ix.streams[row.stream].name,cfg=+name.match(/Config-(\d+)/)[1],b=Buffer.from(A[name]),v=Array.from({length:10},(_,i)=>b.readDoubleLE(row.body+25+8*i)),
    C=v.slice(0,3),B=[0,1,2].map(i=>[v[6+i],v[3+i]]),half=v[9];
   const R=states.map(({cfg,id,j,t})=>{
    const bound=Math.max(...B.flatMap((a,i)=>a.map((x,k)=>Math.abs(t.bounds[i][k]-x))));
    const protrude=Math.max(...B.flatMap((a,i)=>[a[0]-t.bounds[i][0],t.bounds[i][1]-a[1]]),0);
    const radius=Math.abs(half-t.di/2),centre=G.dist(C,t.C);
    return {cfg,id,j,bound,protrude,radius,centre,surfaces:t.surfaces,curves:t.curves};
   });
   out.push({...row,cfg,states:R.length,
    bestBounds:R.slice().sort((a,b)=>a.bound-b.bound).slice(0,2),
    bestRecordFrame:R.slice().sort((a,b)=>a.centre+a.radius-b.centre-b.radius).slice(0,2),
    final:R.filter(r=>r.cfg===cfg&&r.id==='final')});
  }
 }
}
ass(J.size===0);console.log(JSON.stringify(out.sort((a,b)=>a.file.localeCompare(b.file)||a.cfg-b.cfg),null,2));
