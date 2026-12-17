'use strict';

// EXP-427. Predict the full interior row using a separately calibrated boundary step.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, steps, arrays, footers, out] = process.argv.slice(2).map(x=>path.resolve(x));
const P = require(path.join(reader,'src/parasolid/partition'));
const {build} = require(path.join(reader,'src/brep/native'));
const {surfaceEval,surfaceRange} = require(path.join(reader,'src/geom/eval'));
const {extractDisplayLists} = require(path.join(reader,'src/display'));
const rd = p => JSON.parse(zlib.gunzipSync(fs.readFileSync(p)));
const hash = x => crypto.createHash('sha256').update(x).digest('hex');
const key = (...r) => r.join(':');
const pts = p => p.join(',');
const stepsByFace = new Map(), files = new Set();
for (const [d,i,j,off,id,type,count,r] of rd(steps)) {
  if (r.exactInterval && r.adjustedStep) {
    stepsByFace.set(key(d,i,j,off,id), r.adjustedStep);
    files.add(d);
  }
}
const uvArrays = new Map(rd(arrays).filter(r=>r[6][8].length).map(r=>[key(r[0],r[1],r[2],r[4]), r[6][8]]));
const nativeIds = new Map(rd(footers).filter(r=>r[9]&&r[7]===r[8]).map(r=>[key(r[0],r[1],r[2],r[4]), r[8]]));

function bracket(low, high, residual) {
  let a=low, z=high, y=residual(a);
  if (y*residual(z)>=0) throw Error('Unbracketed cut');
  for (let i=0;i<60;i++) {
    const m=(a+z)/2, v=residual(m);
    if (v*y>0) {a=m;y=v;} else {z=m;}
  }
  return (a+z)/2;
}

function analyse(model, face, display, uv, step) {
  if (face.loops.length!==1 || face.surface.type!=='bspline') throw Error('Unexpected native face');
  const s=face.surface;
  const [[u0,u1],[v0,v1]]=surfaceRange(s);
  const u=(u0+u1)/2;
  const edges=face.loops[0].coedges.map(c=>model.edges.get(c.edge).curve);
  const cuttingPlane=edges.filter(c=>c.type==='intersection'&&c.surfaces.includes(s))
                         .flatMap(c=>c.surfaces.filter(other=>other.type==='plane'));
  if (cuttingPlane.length!==1) throw Error('Missing or ambiguous cutting plane');
  const [plane]=cuttingPlane;
  const f=v=>surfaceEval(s,u,v).p.reduce((sum,x,i)=>sum+(x-plane.p[i])*plane.n[i],0);
  const cut=bracket(v0,v1,f);
  const predicted=new Map();
  for (let n=1; v0+n*step<cut; n++) {
    if (n>100000) throw Error('Excessive sample count');
    const v=v0+n*step;
    const p=surfaceEval(s,u,v).p.map(Math.fround);
    predicted.set(Math.fround(v),p);
  }
  const border = new Set(display.edgeAnnotations.filter(r=>r.id).flatMap(r=>
    r.vertices.map(i=>pts(Array.from(display.vertices.slice(3*i,3*i+3))))));
  const observed=new Map();
  for (let i=0;i<display.vertexCount;i++) {
    const p=Array.from(display.vertices.slice(3*i,3*i+3));
    if(!border.has(pts(p))) observed.set(pts(p),[p,uv[i]]);
  }
  let paired=0,uvExact=0,xyzExact=0,maxErrorMetres=0;
  const matched=new Set();
  for (const [p,[U,V]] of observed.values()) {
    const q=predicted.get(V);
    if(!q)continue;
    paired++;
    matched.add(V);
    uvExact+=U===Math.fround(u);
    xyzExact+=pts(p)===pts(q);
    maxErrorMetres=Math.max(maxErrorMetres,Math.hypot(...p.map((x,i)=>x-q[i])));
  }
  return {predicted:predicted.size,observed:observed.size,paired,uvExact,xyzExact,
          missedPrediction:predicted.size-matched.size,maxErrorMetres};
}

const seen=new Set(),result=[];
for (const folder of ['test files new','test files original','test files online']) {
  for (const rel of fs.readdirSync(path.join(root,folder),{recursive:true}).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const raw=fs.readFileSync(path.join(root,folder,rel)),d=hash(raw);
    if (!files.has(d) || seen.has(d)) continue;
    seen.add(d);
    const map=rd(path.join(maps,d+'.json.gz'));
    const s=map.streams.find(r=>r.type==='DisplayLists__ZLB'), all=P.streams(raw);
    const model=build(P.readBody(raw).parsed);
    for (const [j,part] of s.parts.entries()) {
      const b=Buffer.concat(part.chunks.map(([a,z])=>zlib.inflateSync(all[s.name].subarray(a+8,z))));
      for (const face of extractDisplayLists(b,true).faces) {
        const off=uvArrays.get(key(d,s.id,j,face.geometryEnd));
        if(!off)continue;
        const id=nativeIds.get(key(d,s.id,j,off[1][1]));
        const k=key(d,s.id,j,face.geometryEnd,id),step=stepsByFace.get(k);
        if(!step)continue;
        stepsByFace.delete(k);
        const f=model.faces.find(x=>x.displayId===id);
        const uv=Array.from({length:face.vertexCount},(_,i)=>off.map(([x])=>b.readFloatLE(x+16+4*i)));
        result.push([d,s.id,j,face.geometryEnd,id,analyse(model,f,face,uv,step)]);
      }
    }
  }
}
if (stepsByFace.size) throw Error('Missing face with an independently calibrated step');
result.sort((a,b)=>a[0].localeCompare(b[0])||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);
const raw=Buffer.from(JSON.stringify(result));
fs.writeFileSync(out,zlib.gzipSync(raw));
console.log(JSON.stringify({checks:result.map(r=>[r[0].slice(0,8),...r.slice(1)]),rangesSHA256:hash(raw)},null,2));
