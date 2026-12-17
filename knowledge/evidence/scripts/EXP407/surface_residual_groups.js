'use strict';

// EXP-407. Split native surface residuals by edge labels and knot span.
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
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function errors(f,s,vals) {
  if(s.type!=='bspline')return {unsupported:f.vertexCount};
  const marked = new Set(f.edgeAnnotations.filter(e=>e.id).flatMap(e=>e.vertices.map(i=>key(f,i))));
  const indices = new Set(f.edgeAnnotations.filter(e=>e.id).flatMap(e=>e.vertices));
  const domains=[[s.ku[s.du],s.ku[s.ctrl.length]],[s.kv[s.dv],s.kv[s.ctrl[0].length]]];
  const bounds=(x,[a,b])=>x<a? a-x:x>b? x-b:0;
  const classify=(x,[a,b])=>x<a? 'low':x>b? 'high':'inside';
  const ranges=[],c={};
  for(let i=0;i<f.vertexCount;i++){
    const [u,v]=vals[i];
    const slot=marked.has(key(f,i));
    const t=slot?'labelledPosition':'unlabelledPosition';
    const pair=[u,v], flags=pair.map((a,k)=>classify(a,domains[k]));
    let ev;
    try{ev=surfaceEval(s,u,v)}catch{continue;}
    if(!ev.p?.every(Number.isFinite))continue;
    const pos=xyz(f,i),r=pos.map((a,k)=>a-ev.p[k]),e=Math.hypot(...r);
    count(c,t);count(c,'directlyIndexedLabel',Number(indices.has(i)));
    count(c,t+'Over10um',Number(e>1e-5));
    count(c,t+'Near1um',Number(e<=1e-6));
    const outside=flags.some(x=>x!=='inside'),farOutside=pair.some((a,k)=>bounds(a,domains[k])>1e-6);
    count(c,'outsideDomain',Number(outside));count(c,'outsideDomainOver10um',Number(outside&&e>1e-5));
    count(c,'farOutsideDomain',Number(farOutside));count(c,'farOutsideDomainOver10um',Number(farOutside&&e>1e-5));
    if(e>1e-5) {
      const [a,b]=[ev.du,ev.dv],n=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
      const norm=Math.hypot(...n);
      if(norm>0){
        count(c,'normalTested');
        count(c,'mostlyNormal',Number(Math.abs(dot(r,n)/(norm*e))>=0.99));
        count(c,'mostlyNormalPositive',Number(dot(r,n)/(norm*e)>=0.99));
      }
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
