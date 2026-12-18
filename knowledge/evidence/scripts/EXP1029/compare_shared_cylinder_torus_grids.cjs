'use strict';
// EXP-1029. Infer the two base counts from the unshared rings.
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const assert=require('node:assert/strict'), {createHash}=require('node:crypto');
const [reader,...roots]=process.argv.slice(2).map(x=>path.resolve(x));
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
const P=require(reader+'/src/parasolid/partition'), D=require(reader+'/src/display');
const G=require(reader+'/src/geom/eval'), {build}=require(reader+'/src/brep/native');
const J=require(reader+'/src/brep/display-join');
const sha='696d56a5ff27e978475e4caf2941cd32d381d7a513400a82d57841aeeaccac33';
const tau=2*Math.PI, E=1e-4, T=2e-8;
const mod=x=>((x%tau)+tau)%tau;
const gap=(x,y)=>Math.abs(Math.atan2(Math.sin(x-y),Math.cos(x-y)));
const nearest=(list,x)=>Math.min(...list.map(p=>gap(p.a,x)));
const grid=(n,a)=>Array.from({length:n},(_,i)=>mod(a+i*tau/n));

function circle(M,id) {
  const e=M.edges.get(id);
  const c=e.curve.type==='trimmed'?e.curve.basis:e.curve;
  assert(c.type==='circle' && !e.v);
  return {e,c};
}

function points(f,c,s,label) {
  const y=G.cross(s.a,s.x), list=[];
  for (const rec of f.edgeAnnotations??[]) {
    if (rec.id!==label) continue;
    for (const i of rec.vertices) {
      const x=Array.from(f.vertices.slice(i*3,i*3+3)), q=G.sub(x,c.c);
      assert(Math.abs(G.dot(q,s.a))<=T && Math.abs(G.norm(q)-c.r)<=T);
      const a=mod(Math.atan2(G.dot(q,y),G.dot(q,s.x)));
      if (nearest(list,a)>E/4) list.push({a,x});
    }
  }
  return list.sort((a,b)=>a.a-b.a);
}

function nativePhase(c,s) {
  return mod(Math.atan2(G.dot(c.x,G.cross(s.a,s.x)),G.dot(c.x,s.x)));
}

function base(list,phase) {
  assert(list.length>8);
  const step=Math.max(...list.map(({a},i)=>(list[i+1]?.a??list[0].a+tau)-a));
  const n=Math.round(tau/step);
  assert(Math.abs(tau/n-step)<=E);
  const angles=grid(n,phase);
  const error=Math.max(...angles.map(a=>nearest(list,a)));
  assert(error<=E);
  return {n,phase,angles,error};
}

function run(raw) {
  const all=P.streams(raw,codec);
  const native=Object.fromEntries(Object.entries(all).filter(([n])=>!/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(n)));
  const which=P.extractPrimary(raw,native,codec);
  const M=build(P.assemble(native,which.name,codec,{}).parsed);
  const view=D.parseSLDPRT(raw,codec.inflateRaw,codec.inflate);
  const join=J.join(view.faces,M);
  function savedFace(face) {
    const ids=join.flatMap((x,i)=>x.face?.id===face.id?[i]:[]);
    assert.equal(ids.length,1);
    return view.faces[ids[0]];
  }
  const C=M.faces.find(f=>f.id===27),s=C.surface;
  assert.equal(s.type,'cylinder');
  const ring=C.loops.map(L=>{
    assert.equal(L.coedges.length,1);
    const r=circle(M,L.coedges[0].edge);
    return {...r,t:G.dot(s.a,G.sub(r.c.c,s.p))};
  }).sort((a,b)=>a.t-b.t);
  assert.equal(ring.length,2);
  const [low,high]=ring;
  const [other]=M.faces.filter(f=>f.id!==C.id&&f.loops.some(L=>L.coedges.some(e=>e.edge===low.e.id)));
  assert.equal(other.surface.type,'torus');
  const free=other.loops.flatMap(L=>L.coedges).filter(e=>e.edge!==low.e.id);
  assert.equal(free.length,1);
  const inner=circle(M,free[0].edge);
  const Csave=savedFace(C),Tsave=savedFace(other);
  const seenLow=points(Csave,low.c,s,low.e.displayId), seenHigh=points(Csave,high.c,s,high.e.displayId);
  const seenOther=points(Tsave,low.c,s,low.e.displayId), seenInner=points(Tsave,inner.c,s,inner.e.displayId);
  const Cgrid=base(seenHigh,0), Tgrid=base(seenInner,nativePhase(inner.c,s));
  assert(Math.abs(nativePhase(low.c,s)-Tgrid.phase)<=E);
  assert.equal(seenInner.length,Tgrid.n);
  const gone=Cgrid.angles.flatMap((a,i)=>nearest(seenLow,a)>E?[i]:[]);
  const diff=gone.map(i=>nearest(seenLow,Cgrid.angles[i]));
  const nearby=gone.map(i=>nearest(Tgrid.angles.map(a=>({a})),Cgrid.angles[i]));
  const minKept=Math.min(...Cgrid.angles.filter((_,i)=>!gone.includes(i))
    .map(a=>nearest(Tgrid.angles.map(a=>({a})),a)));
  const predicted=[...Cgrid.angles.filter((_,i)=>!gone.includes(i)),...Tgrid.angles];
  assert.equal(predicted.length,seenLow.length);
  assert(predicted.every(a=>nearest(seenLow,a)<=E)&&seenLow.every(({a})=>predicted.some(x=>gap(x,a)<=E)));
  const missingPhaseControl=grid(Tgrid.n,Tgrid.phase+tau/(3*Tgrid.n)).filter(a=>nearest(seenLow,a)<=E).length;
  const bitExact=seenLow.filter(({x})=>seenOther.some(({x:y})=>x.every((v,j)=>Object.is(v,y[j])))).length;
  const crossError=Math.max(...seenLow.map(({x})=>Math.min(...seenOther.map(({x:y})=>G.dist(x,y)))));
  return {file:sha,cylinder:C.id,torus:other.id,sharedEdge:low.e.id,cylinderFreeEdge:high.e.id,
    torusFreeEdge:inner.e.id,counts:{cylinderBase:Cgrid.n,torusBase:Tgrid.n,cylinderFree:seenHigh.length,
      torusFree:seenInner.length,sharedCylinder:seenLow.length,sharedTorus:seenOther.length,bitExact},
    phase:{cylinder:Cgrid.phase,torus:Tgrid.phase,phaseControlMatches:missingPhaseControl},
    fit:{cylinderRingRadians:Cgrid.error,torusRingRadians:Tgrid.error,
      transferredTorusRadians:Math.max(...Tgrid.angles.map(a=>nearest(seenLow,a))),crossErrorMetres:crossError},
    omitted:{indices:gone,storedNearestRadians:diff,baseGridDistanceRadians:nearby,minimumRetainedRadians:minKept,
      chordMetres:nearby.map(d=>2*low.c.r*Math.sin(d/2)),minimumRetainedChordMetres:2*low.c.r*Math.sin(minKept/2)}};
}

for (const root of roots) for (const rel of fs.readdirSync(root,{recursive:true}).sort()) {
  if (!/\.sldprt$/i.test(rel)||rel.split(path.sep).includes('not-a-part')) continue;
  const raw=fs.readFileSync(path.join(root,rel));
  if (createHash('sha256').update(raw).digest('hex')!==sha) continue;
  console.log(JSON.stringify(run(raw),null,2));
  process.exit(0);
}
throw Error('Missing shared-ring fixture');
