'use strict';

// EXP-411. Test interpolation fractions along verified saved boundary chords.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, arrays, footers, out] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { surfaceEval } = require(path.join(reader, 'src/geom/eval'));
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
const sub=(a,b)=>a.map((v,j)=>v-b[j]);
const dot=(a,b)=>a.reduce((s,x,j)=>s+x*b[j],0);
function interpolate(a,b,t){return a.map((x,j)=>x+t*(b[j]-x));}
function distance(a,b){return Math.hypot(...sub(a,b));}
function measure(p,a,b) {
  const ab=sub(b,a),rr=dot(ab,ab);
  if(rr===0)return null;
  const t=dot(sub(p,a),ab)/rr;
  if(t<0||t>1)return null;
  const third=[0,1,2].sort((i,j)=>Math.abs(ab[j])-Math.abs(ab[i]))[0];
  return {t,tAxis:(p[third]-a[third])/ab[third],err:distance(p,interpolate(a,b,t))};
}
function errors(f,s,vals) {
  if(s.type!=='bspline')return {unsupported:f.vertexCount};
  const coords=new Map(),err=new Map(),targets=new Set(), pair=new Map(), labels=new Map(),adjacent=new Map();
  for(let i=0;i<f.vertexCount;i++){
    const p=xyz(f,i),k=key(f,i),[u,v]=vals[i];
    let q;
    try{q=surfaceEval(s,u,v).p;}catch{continue;}
    const d=Math.hypot(...sub(p,q));
    if(!Number.isFinite(d))continue;
    if(!coords.has(k)){coords.set(k,p);pair.set(k,[u,v]);}
    err.set(k,Math.min(d,err.get(k)??Infinity));
    if(d>10e-6)targets.add(k);
  }
  for(const e of f.edgeAnnotations){
    if(!e.id)continue;
    const [p,q]=e.vertices.map(i=>key(f,i));
    if(p===q)continue;
    if(!adjacent.has(e.id))adjacent.set(e.id,new Map());
    const edge=adjacent.get(e.id);
    for(const [a,b] of [[p,q],[q,p]]){
      if(!edge.has(a))edge.set(a,new Set());
      edge.get(a).add(b);
      if(!labels.has(a))labels.set(a,new Set());
      labels.get(a).add(e.id);
    }
  }
  const c={};
  function anchor(edge,p,q) {
    const seen=new Set([p]);
    for(let g=0;g<edge.size;g++){
      if(seen.has(q))return null;
      if(err.get(q)<=1e-6)return [q,g+1];
      seen.add(q);
      const next=[...(edge.get(q)??[])].filter(k=>k!==p);
      if(next.length!==1)return null;
      p=q;q=next[0];
    }
    return null;
  }
  const max={fittedChordMetres:0,ordinalMetres:0}, groups=new Set();
  for(const k of targets){
    count(c,'uniqueOutsidePositions');
    const p=coords.get(k);
    let best=null;
    for(const id of labels.get(k)??[]){
      const edge=adjacent.get(id),ends=[...(edge.get(k)??[])];
      if(ends.length!==2)continue;
      const ab=ends.map(x=>anchor(edge,k,x));
      if(!ab.every(x=>x&&coords.has(x[0])))continue;
      const P=ab.map(x=>coords.get(x[0])),t=measure(p,...P);
      if(!t)continue;
      if(best===null||t.err<best.t.err)best={t,ab,id,P};
    }
    if(!best){count(c,'missingAnchor');continue;}
    const {t,ab,id,P}=best;
    max.fittedChordMetres=Math.max(max.fittedChordMetres,t.err);
    count(c,'fittedNear10nm',Number(t.err<=1e-8));
    const fractions={fitted:t.t,dominantAxis:t.tAxis,ordinal:ab[0][1]/(ab[0][1]+ab[1][1])};
    const [a,b]=ab.map(x=>pair.get(x[0]));
    const u=pair.get(k),abUV=sub(b,a);
    if(dot(abUV,abUV)>0)fractions.parameterChord=dot(sub(u,a),abUV)/dot(abUV,abUV);
    for(const [mode,v] of Object.entries(fractions)){
      const q=interpolate(...P,v),e=distance(p,q);
      count(c,mode+'ExactF32',Number(q.every((x,i)=>Math.fround(x)===p[i])));
      count(c,mode+'Near1nm',Number(e<=1e-9));
      count(c,mode+'Near1um',Number(e<=1e-6));
      if(mode==='ordinal')max.ordinalMetres=Math.max(max.ordinalMetres,e);
    }
    const ds=[2,4,8,16,32,64,128,256];
    const t2=ds.find(d=>distance(p,interpolate(...P,Math.round(t.t*d)/d))<=1e-9);
    count(c,'dyadicDenominatorAtMost256Near1nm',Number(t2!==undefined));
    if(t2!==undefined)count(c,'smallestDyadic.'+t2);
    groups.add(id+'|'+ab.map(x=>x[0]).sort().join('|'));
  }
  count(c,'storedAnchorChords',groups.size);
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
        const summary = errors(face,surface,vals);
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
