'use strict';

const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const E=q=>p.join(__dirname,'..',q);
const graph=require('../EXP915/checked-connected-bends.json');
const A=JSON.parse(execFileSync('node',[E('EXP906/check_sheet_body_atoms.cjs'),root,maps,reader])).find(q=>q.file===graph.file);
const B=JSON.parse(execFileSync('python3',['-B',E('EXP911/read_owned_flat_rectangles.py'),root,maps],
 {env:{...process.env,NATIVE:'1'}})).find(q=>q.file===graph.file);
const P=require(reader+'/src/parasolid/partition'),X=require(reader+'/src/parasolid/xt');
const {build}=require(reader+'/src/brep/native'),{interval,inside}=require(reader+'/src/brep/compare');
const {delta}=require('../EXP659/delta_with_forks.cjs'),G=require(reader+'/src/geom/eval');
const targets=graph.states.filter(r=>r.own.residual>graph.toleranceMetres);
const stock=A.labels.find(q=>!q.parents.length);
const [[,stockState,stockBody]]=stock.matches;
const selected=new Set([...targets.map(q=>q.state),stockState]),parts=new Map();
for(const path of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(path))continue;
 const raw=fs.readFileSync(p.join(root,path)),sha=crypto.createHash('sha256').update(raw).digest('hex');
 if(sha!==graph.file)continue;
 const [part,history]=P.sections(P.streams(raw)['Contents/Config-0-Partition'],0).out;
 assert.equal(part.kind,'partition');
 assert.equal(history.kind,'deltas');
 const bytes=Buffer.from(part.body),parsed=X.parse(bytes,true);
 const d=delta(Buffer.from(history.body),{bytes,parsed},X,(g,L)=>{
  if(selected.has(g.id))parts.set(g.id,build({...parsed,nodes:[...L.values()]}));
 });
 assert(!d.error&&!Object.keys(d.mismatch??{}).length);
 break;
}
assert.equal(parts.size,selected.size);
const base=parts.get(stockState).faces.find(f=>f.id===1&&f.body===stockBody).surface;
assert.equal(base.type,'plane');
const T=1e-9,{sub,dot,cross}=G;
const Eids=f=>f.loops.flatMap(l=>l.coedges.map(q=>q.edge));
const unique=l=>[...new Set(l)];
function bounds(points,wanted){
 const rows=[];
 for(const i of [0,1])for(const sign of [-1,1]){
  const extreme=points.reduce((a,b)=>sign*a.p[i]>sign*b.p[i]?a:b);
  const have=extreme.p[i];
  const target=wanted[i*2+(sign>0?1:0)];
  rows.push({differenceMetres:have-target,source:extreme.source,id:extreme.id});
 }
 return rows;
}
const out=[];
for(const q of targets){
 const link=A.labels.find(v=>v.atom===q.atom&&v.owner===q.owner);
 const [[,id,body]]=link.matches;
 assert.equal(id,q.state);
 const M=parts.get(id);
 const faces=M.faces.filter(f=>f.body===body);
 const box=B.resolved.find(v=>v.atom===q.atom&&v.modifier===q.owner);
 assert(!box.frameParameters);
 const ref=[0,1].flatMap(i=>[Math.min(...box.referenceCorners.map(v=>v[i])),Math.max(...box.referenceCorners.map(v=>v[i]))]);
 const vertices=F=>unique(F.flatMap(f=>Eids(f)).flatMap(i=>M.edges.get(i).v??[]))
                  .map(i=>({p:M.vertices.get(i).p,source:'vertex',id:i}));
 const facePlane=f=>f.surface.type==='plane'&&Math.abs(dot(f.surface.n,base.n))>1-1e-12;
 const skin=offset=>faces.filter(f=>facePlane(f)&&Math.abs(dot(base.n,sub(f.surface.p,base.p))-offset)<=T);
 const lower=skin(0),upper=skin(-graph.stockThicknessMetres);
 const all=vertices(faces),lo=bounds(vertices(lower),ref),hi=bounds(vertices(upper),ref);
 const curves=unique(faces.flatMap(Eids)),types={},unknown=[],hull=[],analytic=[...all],control=[...all];
 for(const i of curves){
  const edge=M.edges.get(i);
  let b=edge.curve;
  while(b.type==='trimmed')b=b.basis;
  types[b.type]=(types[b.type]??0)+1;
  if(b.type==='line')continue;
  if(b.type==='bspline'&&b.ctrl.every(p=>p.length===3&&p.every(Number.isFinite))&&
     (!b.weights||b.weights.every(w=>w>0))){
   hull.push(...b.ctrl.map(p=>({p,source:'spline convex hull',id:i})));continue;
  }
  if(!['circle','ellipse'].includes(b.type)){unknown.push([i,b.type]);continue;}
  const I=interval(edge,M.vertices),axis2=cross(b.n,b.x);
  const r=b.type==='circle'?b.r:b.r1,s=b.type==='circle'?b.r:b.r2;
  for(const j of [0,1]){
   const angle=Math.atan2(s*axis2[j],r*b.x[j]);
   for(const t of [I.t0,I.t1,angle,angle+Math.PI])if(inside(I,t,1e-12)){
    analytic.push({p:G.curvePoint(b,t),source:b.type,id:i});
    const active=b.type==='circle'?{...b,r:b.r+1e-6}:{...b,r1:b.r1+1e-6,r2:b.r2+1e-6};
    control.push({p:G.curvePoint(active,t),source:b.type,id:i});
   }
  }
 }
 out.push({atom:q.atom,owner:q.owner,state:id,body,box:box.body,lowerFaces:lower.map(f=>f.id),
           upperFaces:upper.map(f=>f.id),lower:lo,upper:hi,allVertices:bounds(all,ref),classes:types,
           analytical:bounds(analytic,ref),analyticalPlusSplineHull:bounds([...analytic,...hull],ref),
           radiusControl:bounds(control,ref),notBounded:unknown});
}
const err=x=>Math.max(...x.map(y=>Math.abs(y.differenceMetres)));
const exact=out.filter(q=>err(q.lower)<=T&&err(q.upper)<=T);
assert.equal(exact.length,1);assert.equal(exact[0].atom,104);
assert(out.filter(q=>q.atom!==104).every(q=>err(q.allVertices)>.015&&err(q.analytical)<4e-8&&err(q.radiusControl)>1e-7));
console.log(JSON.stringify({file:graph.file,toleranceMetres:T,rows:out},null,2));
