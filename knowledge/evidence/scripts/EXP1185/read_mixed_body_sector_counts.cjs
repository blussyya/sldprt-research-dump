'use strict';

const fs=require('node:fs'),p=require('node:path'),z=require('node:zlib'),{createHash}=require('node:crypto');
const [root,reader,selected]=process.argv.slice(2).map(x=>p.resolve(x));
const D=require(reader+'/src/display'),G=require(reader+'/src/geom/eval'),P=require(reader+'/src/parasolid/partition');
const XT=require(reader+'/src/parasolid/xt'),H=require(reader+'/src/container/history');
const U=require(reader+'/src/container/modern'),{build}=require(reader+'/src/brep/native');
const {interval}=require(reader+'/src/brep/compare');
const SELECT=new Set(JSON.parse(fs.readFileSync(selected)));
const tau=2*Math.PI, E=1e-9, H0=1e-12, ANG=4e-5, counts={}, rows=[],seen=new Set();
const wrap=(x,n)=>((x%n)+n)%n;
function bump(k,n=1){counts[k]=(counts[k]??0)+n;}

const base=c=>c?.type==='trimmed'?base(c.basis):c;
function fullRing(lp,M){
  const parts=[];
  const rings=lp.coedges.map(q=>{const e=M.edges.get(q.edge);return base(e?.curve)?.type==='circle'?interval(e,M.vertices):null;});
  if(!rings.length||rings.some(q=>q?.c?.type!=='circle'))return null;
  const C=rings[0].c, x=C.x,y=G.cross(C.n,x);
  for(const R of rings){
    const c=R.c,w=R.t1-R.t0;
    if(G.dist(c.c,C.c)>E||Math.abs(c.r-C.r)>E||G.norm(G.cross(c.n,C.n))>H0||w<=H0||w>tau+E)return null;
    const u=G.dot(c.n,C.n)>0?R.t0:R.t1,d=G.sub(G.curvePoint(c,u),C.c);
    const a=wrap(Math.atan2(G.dot(d,y),G.dot(d,x)),tau);
    if(w>=tau-E)parts.push([0,tau]);
    else if(a+w<=tau)parts.push([a,a+w]);
    else parts.push([a,tau],[0,a+w-tau]);
  }
  let end=0;
  for(const [a,b]of parts.sort((x,y)=>x[0]-y[0])){
    if(Math.abs(a-end)>E)return null;
    end=b;
  }
  return Math.abs(end-tau)<=E?C:null;
}
function source(face,M){
  const s=face.surface;
  if(face.sameSense||s?.type!=='cylinder'||face.loops.length!==2)return null;
  const rings=face.loops.map(q=>fullRing(q,M));
  if(rings.some(q=>!q||Math.abs(q.r-s.r)>E||G.norm(G.cross(q.n,s.a))>H0||
                 G.norm(G.cross(G.sub(q.c,s.p),s.a))>E))return null;
  const levels=rings.map(q=>G.dot(G.sub(q.c,s.p),s.a)).sort((a,b)=>a-b);
  if(levels[1]-levels[0]<E)return null;
  return {face:face.id,body:face.body,p:s.p,a:s.a,x:s.x,y:G.cross(s.a,s.x),r:s.r,levels};
}
function nativeParts(raw,S){
  const names=Object.keys(S);
  const keys=names.filter(k=>/(?:^|\/)(?:Config-\d+-)?Partition$/.test(k)).sort();
  const shapes=[];
  for(const name of keys){
    const block=P.sections(S[name],0).out.find(v=>v.kind==='partition');
    if(!block)continue;
    const m=XT.parse(Buffer.from(block.body),true);
    if(m.error)continue;
    let M;
    try{M=build(m);}catch{continue;}
    for(const f of M.faces){
      const q=source(f,M);
      if(q)shapes.push({...q,partition:name});
    }
  }
  return shapes;
}
function railMesh(q,F){
  if(F.stripLengths.length!==1||F.vertices.length<18)return null;
  const n=(F.vertices.length/3-2)/2;
  if(!Number.isInteger(n)||n<3||F.triangleIndices.length!==6*n)return null;
  const points=[];
  const components=[new Set(),new Set()];
  let phase=0;
  for(let j=0;j<F.vertices.length;j+=3){
    const p=Array.from(F.vertices.slice(j,j+3)),d=G.sub(p,q.p),t=G.dot(d,q.a);
    const eps=Math.max(2e-9,2e-7*Math.max(...p.map(Math.abs)),q.r*3e-5);
    const r=Math.hypot(G.dot(d,q.x),G.dot(d,q.y));
    const [a,b]=q.levels.map(x=>Math.abs(t-x));
    if(Math.min(a,b)>eps||Math.abs(r-q.r)>eps||Math.abs(a-b)<eps)return null;
    const angle=Math.atan2(G.dot(d,q.y),G.dot(d,q.x));
    const step=Math.round(angle*n/tau),rail=a<b?0:1;
    const residual=Math.abs(angle-step*tau/n);
    phase=Math.max(phase,residual);
    const k=wrap(step,n);
    components[rail].add(k);
    points.push([rail,k]);
  }
  if(phase>ANG||components.some(r=>r.size!==n))return null;
  for(let j=2;j<points.length;j++){
    if(points[j][0]!==points[j-2][0]||points[j][0]===points[j-1][0]||
       wrap(points[j][1]-points[j-2][1],n)!==1)return null;
  }
  return {n,first:points[0],second:points[1],phase};
}

for(const file of fs.readdirSync(root,{recursive:true}).sort()){
  if(!file.toLowerCase().endsWith('.sldprt'))continue;
  const raw=fs.readFileSync(p.join(root,file)),h=createHash('sha256').update(raw).digest('hex').slice(0,8);
  if(!SELECT.has(h)||seen.has(h))continue;
  seen.add(h);
  let S;
  try{S=P.streams(raw);}catch{bump('unsupportedContainer');continue;}
  const names=Object.keys(S),save=H.saved(names,k=>S[k]),legacy=U.isOLE2(raw);
  const version=U.displayListsVersion(S)??(legacy?(save.version??save.history.at(-1)?.version):null);
  if(!version){bump('unclassifiedHeader');continue;}
  const shapes=nativeParts(raw,S);
  if(!shapes.length)continue;
  const F=D.parseSLDPRT(raw,z.inflateRawSync,z.inflateSync);
  if(!F.faces.length)continue;
  const q0=[];
  for(const q of shapes){
    const candidates=[];
    for(const [index,f]of F.faces.entries()){
      const a=railMesh(q,f);
      if(a)candidates.push([index,a]);
    }
    if(candidates.length===1)q0.push([q.face,...candidates[0],q]);
    if(candidates.length>1)bump('ambiguousCacheMatches');
  }
  const chosen=new Map();
  for(const [face,idx,a,q] of q0){
    if(!chosen.has(idx)){chosen.set(idx,[face,a,q]);continue;}
    const old=chosen.get(idx);
    if(old && (a.n!==old[1].n || a.first.join(':')!==old[1].first.join(':') ||
               a.second.join(':')!==old[1].second.join(':')))chosen.set(idx,null);
  }
  if(chosen.size)bump('filesWithMatchedCylinders');
  for(const [idx,item]of chosen){
    if(item===null){bump('nonidenticalSourceWitnesses');continue;}
    const [face,a,q]=item;
    const low=version>=8000?0:a.n-1;
    const pass=a.first[0]===0&&a.first[1]===low&&a.second[0]===1&&a.second[1]===0;
    rows.push({h,face,displayIndex:idx,save:save.version,writer:version,legacy,body:q.body,partition:q.partition,radiusMetres:q.r,heightMetres:q.levels[1]-q.levels[0],...a,pass});
    bump('compared');bump('startMatches',+pass);
  }
}
console.log(JSON.stringify({counts,rows},null,1));
