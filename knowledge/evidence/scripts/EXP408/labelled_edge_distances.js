'use strict';

// EXP-408. Compare off-surface display positions with their labelled native edges.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, arrays, footers, out] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { surfaceEval, curveProject, curvePoint } = require(path.join(reader, 'src/geom/eval'));
const { extractDisplayLists } = require(path.join(reader, 'src/display'));
const hash = v => crypto.createHash('sha256').update(v).digest('hex');

const spans = new Map();
for (const [d,i,j,c,z,n,v] of JSON.parse(zlib.gunzipSync(fs.readFileSync(arrays)))) {
  if (v[8].length) spans.set([d,i,j,z].join(':'), v[8]);
}
const sources = new Map(), wanted = new Set();
for (const [d,i,j,c,p,at,kind,value,native,complete] of JSON.parse(zlib.gunzipSync(fs.readFileSync(footers)))) {
  if (c === 7000 && Number.isInteger(native) && value === native && complete) {
    sources.set([d,i,j,p].join(':'), native);
    wanted.add(d);
  }
}
const seen = new Set(), byType = {}, byFile = {}, rows = [];
function count(o,k,n=1) {o[k] = (o[k] ?? 0) + n;}
const xyz=(f,i)=>Array.from(f.vertices.slice(i*3,i*3+3));
const key=(f,i)=>xyz(f,i).join(',');
const distance=(a,b)=>Math.hypot(...a.map((v,j)=>v-b[j]));
function gap(curve,p) {
  try {
    const r=curveProject(curve,p);
    if(!Number.isFinite(r.d))return undefined;
    if(curve.type==='trimmed'){
      const a=Math.min(curve.t0,curve.t1),b=Math.max(curve.t0,curve.t1);
      if (r.t<a||r.t>b) return Math.min(distance(curvePoint(curve,a),p),distance(curvePoint(curve,b),p));
    }
    return r.d;
  } catch {return undefined;}
}
function errors(f, nf, vals, model) {
  const s=nf.surface;
  if(s.type!=='bspline')return {unsupported:f.vertexCount};
  const own=new Map(nf.loops.flatMap(l=>l.coedges.map(x=>model.edges.get(x.edge))).map(e=>[e.displayId,e]));
  const tags=new Map(),cache=new Map();
  for(const e of f.edgeAnnotations){
    if(!e.id)continue;
    for(const i of e.vertices){
      const k=key(f,i);
      if(!tags.has(k))tags.set(k,new Set());
      tags.get(k).add(e.id);
    }
  }
  const c={},max={nativeEdgeErrorMetres:0,faceErrorMetres:0};
  for(let i=0;i<f.vertexCount;i++){
    const p=xyz(f,i),t=tags.get(key(f,i));
    const [u,v]=vals[i];
    let q;
    try {q=surfaceEval(s,u,v).p;} catch{continue;}
    if(!q?.every(Number.isFinite))continue;
    const d=distance(p,q);
    if(d<=10e-6)continue;
    count(c,'offFace');
    max.faceErrorMetres=Math.max(max.faceErrorMetres,d);
    if(!t){count(c,'noEdgeLabels');continue;}
    let r=cache.get(key(f,i));
    if(!r){
      r=[];
      for(const id of t) {
        const e=own.get(id);
        if(!e)continue;
        const g=gap(e.curve,p);
        if(g!==undefined)r.push([g,e.tolerance,e.curve.type,e.tolerant]);
      }
      r.sort((a,b)=>a[0]-b[0]);
      cache.set(key(f,i),r);
    }
    if(!r.length){count(c,'edgeEvaluationUnavailable');continue;}
    const [e,tol,type,tolerant]=r[0];
    max.nativeEdgeErrorMetres=Math.max(max.nativeEdgeErrorMetres,e);
    count(c,'edgeEvaluated');
    count(c,'bestEdge.'+type);
    count(c,'edgeWithin1um',Number(e<=1e-6));
    count(c,'edgeWithin10um',Number(e<=1e-5));
    count(c,'edgeBetterThanFace',Number(e<d));
    count(c,'edgeAlreadyTolerant',Number(tolerant));
    if(Number.isFinite(tol)&&tol>0){
      count(c,'edgeTolerancePresent');
      count(c,'withinEdgeTolerance',Number(e<=tol));
    }
  }
  return {c,max};
}

for (const folder of ['test files new', 'test files original', 'test files online']) {
  for (const rel of fs.readdirSync(path.join(root, folder), { recursive: true }).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const raw = fs.readFileSync(path.join(root,folder,rel)), sha = hash(raw);
    if (!wanted.has(sha) || seen.has(sha)) continue;
    seen.add(sha);
    const m = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps,sha+'.json.gz'))));
    const s = m.streams.find(t => t.type === 'DisplayLists__ZLB'), streams = P.streams(raw);
    const model = build(P.readBody(raw).parsed);
    const natives = new Map();
    for (const f of model.faces) {
      if (!natives.has(f.displayId)) natives.set(f.displayId, []);
      natives.get(f.displayId).push(f);
    }
    for (const [j,section] of s.parts.entries()) {
      const data = Buffer.concat(section.chunks.map(([a,z]) => zlib.inflateSync(streams[s.name].subarray(a+8,z))));
      for (const face of extractDisplayLists(data,true).faces) {
        const a = spans.get([sha,s.id,j,face.geometryEnd].join(':'));
        if (!a) continue;
        const id = sources.get([sha,s.id,j,a[1][1]].join(':'));
        if (id === undefined || natives.get(id)?.length !== 1) continue;
        const surface = natives.get(id)[0].surface;
        const vals = Array.from({length: face.vertexCount},(_,i) =>
          a.map(([p]) => data.readFloatLE(p + 16 + 4 * i)));
        const summary = errors(face,natives.get(id)[0],vals,model);
        const c = byType[surface.type] ?? (byType[surface.type] = {});
        const f = byFile[sha.slice(0,8)] ?? (byFile[sha.slice(0,8)] = {});
        count(c,'faces'); count(c,'vertices',face.vertexCount);
        count(f,'faces'); count(f,'vertices',face.vertexCount);
        for (const [key,n] of Object.entries(summary.c??summary)) count(c,key,n);
        rows.push([sha,s.id,j,face.geometryEnd,id,surface.type,face.vertexCount,summary]);
      }
    }
  }
}
rows.sort((a,b) => a[0].localeCompare(b[0]) || a[1] - b[1] || a[2] - b[2] || a[3] - b[3]);
const data = Buffer.from(JSON.stringify(rows));
fs.writeFileSync(out,zlib.gzipSync(data));
console.log(JSON.stringify({byType,byFile,rangesSHA256:hash(data)},null,2));
