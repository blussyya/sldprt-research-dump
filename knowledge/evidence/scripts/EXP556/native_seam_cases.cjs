'use strict';

// EXP-556. Check sensitivity to the cylinder's chart phase or angular test.
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const crypto=require('node:crypto');
const Module=require('node:module');
const [fixture,reader,target]=process.argv.slice(2).map(x=>path.resolve(x));
const load=n=>require(path.join(reader,'src',n));
const P=load('parasolid/partition');
const N=load('brep/native');
const G=load('geom/eval');
const Q=load('brep/procedural');
const S=load('brep/split');
const W=load('step/write');
const cv={inflateRaw:x=>zlib.inflateRawSync(x),inflate:x=>zlib.inflateSync(x)};
const raw=fs.readFileSync(fixture);
const sha=crypto.createHash('sha256').update(raw).digest('hex');
const choice={
  'e2f2a4c06c30c431fb69c6854fdfe5a9194aed34244ee5e0388fb7ec070ff5b8':['137464',879],
  'ce779048d9729d26ab0d1ac66aeb529f420dd1e07a048924d6e65053c4b5e29b':['108008',2107],
};
if(!choice[sha])throw Error('wrong fixture');
const [key,id]=choice[sha];
const all=Object.fromEntries(Object.entries(P.streams(raw,cv)).filter(([name])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(name)));
const cfg=P.extractPrimary(raw,all,cv);
const n=N.build(P.assemble(all,cfg.name,cv,{}).parsed);
const r=Q.resolve(n,{});
const face=r.faces.find(f=>f.id===id);
const cyl=face.surface;
if(cyl.type!=='cylinder'||r.report.pcurveEdges)throw Error('unexpected resolved surface');

function counts(geometry){
  const faces=new Map(geometry.faces.map(f=>[f.id,f]));
  const shells=geometry.bodies.flatMap(b=>b.regions.flatMap(region=>region.shells));
  let one=0,more=0;
  for(const s of shells){
    const uses=new Map();
    for(const id of s.faces){
      for(const l of faces.get(id).loops)for(const c of l.coedges)uses.set(c.edge,(uses.get(c.edge)||0)+1);
    }
    one+=[...uses.values()].filter(x=>x===1).length;
    more+=[...uses.values()].filter(x=>x>2).length;
  }
  return [one,more];
}

function attempt(split,model,name){
  let out;
  try{out=split(model);}catch(e){return {error:e.message};}
  const text=W.write(out,{name:'part'});
  fs.writeFileSync(path.join(target,name+'.step'),text);
  const [oneUse,overUse]=counts(out);
  return {faces:out.faces.length,oneUse,overUse,pieces:out.faces.filter(f=>f.source===id).length};
}

function phaseChecks(){
  const y=G.cross(cyl.a,cyl.x);
  return [0,-1e-7,1e-7,-1e-5,1e-5,-.01,.01,Math.PI/7,-Math.PI/7,Math.PI/2].map((phase,i)=>{
    const x=G.add(G.mul(cyl.x,Math.cos(phase)),G.mul(y,Math.sin(phase)));
    const adj={...cyl,x};
    const model={...r,faces:r.faces.map(f=>f.surface===cyl?{...f,surface:adj}:f)};
    let separation=0;
    for(let j=0;j<16;j++)for(const v of [-.1,0,.1]){
      const u=j*Math.PI/8;
      separation=Math.max(separation,G.dist(G.surfaceEval(cyl,u,v).p,G.surfaceEval(adj,u-phase,v).p));
    }
    const artifact=key+'-phase'+i;
    return {phaseRadians:phase,chartPointSeparationMetres:separation,artifact,...attempt(S.split,model,artifact)};
  });
}

function isolatedSplit(w){
  // Compile an in-memory copy of the pinned reader. Only the two u tests change.
  const file=path.join(reader,'src/brep/split.js');
  const source=fs.readFileSync(file,'utf8');
  const match=/Math\.abs\(u-C\.u([01])\)<1e-7/g;
  if([...source.matchAll(match)].length!==2)throw Error('splitter source moved');
  const isolate=new Module(file,module);
  isolate.filename=file;
  isolate.paths=Module._nodeModulePaths(path.dirname(file));
  isolate._compile(source.replace(match,'Math.abs(u-C.u$1)<'+w),file);
  return isolate.exports.split;
}

function toleranceChecks(){
  return [1e-7,1.6e-7,1.64e-7,2e-7,1e-6,1e-5].map((w,i)=>{
    const artifact=key+'-tol'+i;
    return {angularTestRadians:w,artifact,...attempt(isolatedSplit(w),r,artifact)};
  });
}

const endpointOffsets=key==='108008'?[433,1535].map(id=>{
  const uv=G.surfaceInverse(cyl,n.vertices.get(id).p);
  return Math.abs(Math.atan2(Math.sin(uv.u),Math.cos(uv.u)));
}):null;
const cases=key==='137464'?phaseChecks():toleranceChecks();
console.log(JSON.stringify({case:key,sha:sha.slice(0,8),nativeFace:id,radiusMetres:cyl.r,nativeLoopSizes:face.loops.map(l=>l.coedges.length),
  maxResolvedFitMetres:r.report.maxError,endpointAngularOffsetsRadians:endpointOffsets,cases},null,2));
