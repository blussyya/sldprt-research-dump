'use strict';

// EXP-422. Compare saved vertex normals with native and chord-interpolated normals.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, arrays, footers, out] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { surfaceEval, cross, unit, mul } = require(path.join(reader, 'src/geom/eval'));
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
function chord(p,a,b) {
  const ab=sub(b,a),rr=dot(ab,ab);
  if(rr===0)return Infinity;
  const t=dot(sub(p,a),ab)/rr;
  if(t<0||t>1)return Infinity;
  return Math.hypot(...sub(p,a.map((x,j)=>x+ab[j]*t)));
}
function errors(f,s,vals) {
  if(s.type!=='bspline')return {unsupported:f.vertexCount};
  const coords=new Map(),err=new Map(),targets=new Set(),labels=new Map(),adjacent=new Map(), normals=new Map(), c={};
  for(let i=0;i<f.vertexCount;i++){
    const p=xyz(f,i),k=key(f,i),[u,v]=vals[i];
    let y;
    try{y=surfaceEval(s,u,v);}catch{continue;}
    if(!y.p?.every(Number.isFinite))continue;
    const d=Math.hypot(...sub(p,y.p));
    if(!Number.isFinite(d))continue;
    let n=unit(cross(y.du,y.dv));
    if(!n.every(Number.isFinite)||!(Math.hypot(...n)>0))continue;
    const saved=Array.from(f.normals.slice(i*3,i*3+3));
    const side=dot(n,saved);
    const signed=n.map(x=>x*(side<0?-1:1)), e=Math.hypot(...sub(saved,signed));
    const group=d>1e-5?'offSurface':'other';
    count(c,group+'Normals');
    count(c,group+'DirectNativePositive',Number(side>0));
    count(c,group+'NativeVectorNear1em5',Number(e<=1e-5));
    count(c,group+'NativeVectorExactF32',Number(signed.every((x,j)=>Math.fround(x)===saved[j])));
    if(!coords.has(k)){coords.set(k,p);normals.set(k,saved);}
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
  function anchor(edge,p,q) {
    const seen=new Set([p]);
    for(let g=0;g<edge.size;g++){
      if(seen.has(q))return null;
      if(err.get(q)<=1e-6)return q;
      seen.add(q);
      const next=[...(edge.get(q)??[])].filter(k=>k!==p);
      if(next.length!==1)return null;
      p=q;q=next[0];
    }
    return null;
  }
  for(const p of targets){
    let best=null;
    for(const id of labels.get(p)??[]){
      const edge=adjacent.get(id),ends=[...(edge.get(p)??[])];
      if(ends.length!==2)continue;
      const ab=ends.map(x=>anchor(edge,p,x));
      if(!ab.every(k=>k&&coords.has(k)))continue;
      const d=chord(coords.get(p),...ab.map(x=>coords.get(x)));
      if(!best||d<best.d)best={d,ab};
    }
    if(!best||best.d>1e-6)continue;
    const [a,b]=best.ab.map(k=>coords.get(k)),ab=sub(b,a);
    const t=dot(sub(coords.get(p),a),ab)/dot(ab,ab);
    const [v,w]=best.ab.map(k=>normals.get(k));
    const naive=v.map((x,j)=>x+(w[j]-x)*t);
    const saved=normals.get(p);
    count(c,'checkedChordNormals');
    for(const [tag,n] of [['linear',naive],['unitLinear',unit(naive)]]){
      const e=Math.hypot(...sub(n,saved));
      count(c,tag+'Near1em5',Number(e<=1e-5));
      count(c,tag+'ExactF32',Number(n.every((x,j)=>Math.fround(x)===saved[j])));
    }
  }
  return c;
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
        for (const [key,n] of Object.entries(summary)) count(c,key,n);
        rows.push([sha,s.id,j,face.geometryEnd,id,surface.type,face.vertexCount,summary]);
      }
    }
  }
}
rows.sort((a,b) => a[0].localeCompare(b[0]) || a[1] - b[1] || a[2] - b[2] || a[3] - b[3]);
const data = Buffer.from(JSON.stringify(rows));
fs.writeFileSync(out,zlib.gzipSync(data));
console.log(JSON.stringify({byType,byFile,rangesSHA256:hash(data)},null,2));
