'use strict';

// EXP-837. Compare stored source paths and patterned cuts with the owning native bodies.

const fs=require('node:fs'),p=require('node:path'),zip=require('node:zlib'),{createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,maps,reader]=process.argv.slice(2).map(x=>p.resolve(x));
const K=JSON.parse(execFileSync('python3',['-B',p.join(__dirname,'read_versioned_split_selections.py'),root,maps,'original','-']));
const expected=new Map([
 ['68faf799',['final:0',102,2,{5:1}]],['9fb2105a',['final:0',102,2,{5:1}]],
 ['4803f393',[43061,151,13474,{1:1}]],['d77ec77a',[1802,108,2,{1:1,2:1,3:1,4:1}]],
 ['daa6e9e9',[8262,113,7074,{1:11}]],
]);
const X=require(p.join(reader,'src/parasolid/xt.js'));
const P=require(p.join(reader,'src/parasolid/partition.js'));
const {topology}=require(p.join(reader,'src/parasolid/topology.js'));
const {build}=require(p.join(reader,'src/brep/native.js'));
const {delta}=require('../EXP659/delta_with_forks.cjs');
const T=1e-9;
const angular=2*Math.PI;
const wrap=a=>((a+Math.PI)%angular+angular)%angular-Math.PI;
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
const sub=(a,b)=>a.map((x,j)=>x-b[j]);
const add=(a,b)=>a.map((x,j)=>x+b[j]);
const mul=(a,s)=>a.map(x=>x*s);
const norm=a=>Math.hypot(...a);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];


function attrs(V){
 const N=new Map(V.nodes.map(n=>[n.index,n])),body=new Map(),mode=new Map();
 for(const n of N.values()){
  if(n.type!==81)continue;
  const tag=N.get(N.get(n.values.definition)?.values?.identifier)?.values?.string;
  if(tag!=='ATOM_ID_2001'&&tag!=='LAST_BODY_MODIFYING_FEATURE_ID')continue;
  const w=n.values.fields.flatMap(j=>N.get(j)?.type===82?Array.from(N.get(j).values.values):[]);
  if(w.length===1)(tag==='ATOM_ID_2001'?body:mode).set(n.values.owner,w[0]);
 }
 return [body,mode];
}

function sample(M,e){
 const pts=(e.v??[]).filter(Boolean).map(k=>M.vertices.get(k).p),C=e.curve;
 if(C.type==='intersection')return [...C.chart.map(p=>p.slice(0,3)),...pts];
 if(C.type==='line')return pts;
 if(C.type==='circle'&&!pts.length){
  const W=cross(C.n,C.x);
  return Array.from({length:12},(_,j)=>add(C.c,mul(add(mul(C.x,Math.cos(j*angular/12)),
      mul(W,Math.sin(j*angular/12))),C.r)));
 }
 if(C.type==='circle'&&pts.length===2){
  const W=cross(C.n,C.x),angs=pts.map(v=>{const U=sub(v,C.c);return Math.atan2(dot(U,W),dot(U,C.x));});
  const h=angs[0]+.5*wrap(angs[1]-angs[0]);
  return [...pts,add(C.c,mul(add(mul(C.x,Math.cos(h)),mul(W,Math.sin(h))),C.r))];
 }
 return [];
}

function project(scope,M,N,body,shift){
 const columns=[0,1,2].map(j=>[N.M[j],N.M[j+3],N.M[j+6]]);
 const F=M.faces.filter(f=>f.body===body),I=new Map();
 for(const f of F)for(const L of f.loops)for(const c of L.coedges){
  if(!I.has(c.edge))I.set(c.edge,[]);
  I.get(c.edge).push(f);
 }
 if(!F.length)throw Error('body missing');
 const rows=[],counts={};
 for(const [id,neighbors] of I){
  if(neighbors.length!==2||neighbors[0].id===neighbors[1].id||neighbors[0].surface!==neighbors[1].surface)continue;
  const e=M.edges.get(id),X=sample(M,e);
  if(X.length<2||X.some(p=>p.length!==3||p.some(x=>!Number.isFinite(x))))continue;
  const Q=X.map(p=>columns.slice(0,2).map((c,j)=>dot(c,p)+N.T[j]-shift[j]));
  const matches=[];
  for(const [key,A,B,C] of N.profile){
   const d=sub(B,A);
   const W=Q.map(v=>{
    if(!C){
     const h=dot(sub(v,A),d)/dot(d,d);
     return [h,norm(sub(v,add(A,mul(d,h))))];
    }
    const E=sub(A,C),F=sub(B,C),U=sub(v,C);
    const a=Math.atan2(E[1],E[0]),span=wrap(Math.atan2(F[1],F[0])-a);
    const h=wrap(Math.atan2(U[1],U[0])-a)/(Math.abs(span)>1e-8?span:angular)+ (Math.abs(span)>1e-8?0:.5);
    return [h,Math.abs(norm(U)-norm(E))];
   });
   if(W.some(([h,m])=>!Number.isFinite(h)||!Number.isFinite(m)))continue;
   const lo=Math.min(...W.map(q=>q[0])),hi=Math.max(...W.map(q=>q[0]));
   const err=Math.max(...W.map(q=>q[1]));
   if(err<=T&&hi-lo>1e-7&&lo>=-1e-6&&hi<=1.000001)
    matches.push({edge:id,key,fraction:[lo,hi],maxMetres:err,samples:X.length,
                  faces:neighbors.map(f=>f.id),carrier:neighbors[0].surface.node,curve:e.curve.type,
                  ...(N.band?{bounds:Q.map(q=>q[1]).sort((a,b)=>a-b)}:{})});
  }
  if(matches.length>1)throw Error('projected edge fits two source paths at '+scope);
  if(matches.length===1){
   const [w]=matches;
   rows.push(w);
   counts[w.key]=(counts[w.key]??0)+1;
  }
 }
 return {rows,counts,faces:F.length,edgeCount:I.size};
}


function metric(G,R){
 if(G.length!==R.length)return null;
 return Math.max(...G.flatMap(([a,b],j)=>[Math.abs(a-R[j][0]),Math.abs(b-R[j][1])]));
}
function complement(N,pitch){
 const [lo,hi]=N.seedGap,G=[];
 for(let i=0;i<N.count;i++){
  const a=Math.max(0,lo-i*pitch),b=Math.min(N.yLength,hi-i*pitch);
  if(a<b)G.push([a,b]);
 }
 G.sort((a,b)=>a[0]-b[0]);
 let k=0;
 const R=[];
 for(const [a,b] of G){
  if(a>k)R.push([k,a]);
  k=Math.max(k,b);
 }
 if(k<N.yLength)R.push([k,N.yLength]);
 return R;
}

const processed=new Set(),report=[];
for(const folder of ['test files original','test files new','test files online']){
 const dir=p.join(root,folder);
 for(const rel of fs.readdirSync(dir,{recursive:true}).sort()){
  if(!rel.toLowerCase().endsWith('.sldprt')||rel.includes('not-a-part'))continue;
  const b=fs.readFileSync(p.join(dir,rel)),h=createHash('sha256').update(b).digest('hex');
  const N=K.find(x=>x.file===h);
  if(!N||processed.has(h))continue;
  processed.add(h);
  const [now,atom,body,counts]=expected.get(h.slice(0,8));
  const s=JSON.parse(zip.gunzipSync(fs.readFileSync(p.join(maps,h+'.json.gz')))).streams[N.stream];
  const files=P.streams(b),sections=P.sections(files[s.name.replace(/-ResolvedFeatures$/,'-Partition')],0);
  if(sections.error)throw Error('partition framing');
  let before,yes=null,prior=null;
  const state=(V,id,next)=>{
   if(id!==now&&id!==before)return;
   const [A,F]=attrs(V);
   if(!A.has(body)||topology(V).errors.length)throw Error('wrong state at '+id);
   const M=build(V);
   const result=project(id,M,N,body,[0,0]);
   if(id===now){
    if(A.get(body)!==atom||F.get(body)!==N.owner||yes)throw Error('wrong owner at '+id);
    const shifted=project(id,M,N,body,[1e-6,3e-6]).rows.length;
    const other=N.alt?project(id,M,{...N,M:N.alt},body,[0,0]).rows.length:null;
    if(JSON.stringify(result.counts)!==JSON.stringify(counts)||shifted||other)
     throw Error(JSON.stringify({id,counts:result.counts,shifted,other}));
    yes={shifted,other,...result};
    before=next;
   }else{
    prior={state:id,owner:F.get(body),atom:A.get(body),faces:result.faces,matchingEdges:result.rows.length};
   }
  };
  for(const [j,sec] of sections.out.entries()){
   if(sec.kind!=='partition')continue;
   const bytes=Buffer.from(sec.body),parsed=X.parse(bytes,true);
   if(parsed.error)throw Error('native decode');
   state(parsed,'final:'+j,null);
   const next=sections.out[j+1];
   if(next?.kind!=='deltas')continue;
   const q=delta(Buffer.from(next.body),{bytes,parsed},X,(g,live)=>{
    state({...parsed,nodes:[...live.values()]},g.id,g.to);
   });
   if(q.error||Object.keys(q.mismatch??{}).length)throw Error('native replay '+JSON.stringify(q.error??q.mismatch));
  }
  if(!yes||(typeof now==='number'&&!prior))throw Error(JSON.stringify({h,now,before,prior}));
  let pattern=null;
  if(N.band){
   const G=yes.rows.map(q=>q.bounds).sort((a,b)=>a[0]-b[0]);
   const m=metric(G,N.band.intervals);
   const wrongPitch=metric(G,complement(N.band,N.band.pitch+1e-6));
   const reversed=complement(N.band,-N.band.pitch);
   if(G.length!==11||m===null||m>T||wrongPitch===null||wrongPitch<T||reversed.length===11)
    throw Error(JSON.stringify({m,wrongPitch,wrongDirectionIntervals:reversed.length}));
   pattern={intervals:G.length,maxEndpointMetres:m,wrongPitchEndpointMetres:wrongPitch,
            wrongDirectionIntervals:reversed.length};
  }
  for(const q of yes.rows)delete q.bounds;
  report.push({file:h,save:N.save,owner:N.owner,sketch:N.sketch,state:now,atom,body,...yes,prior,pattern});
 }
}
if(processed.size!==K.length)throw Error('missing fixture');
console.log(JSON.stringify({cases:report,maxMetres:Math.max(...report.flatMap(q=>q.rows.map(x=>x.maxMetres)))}));
