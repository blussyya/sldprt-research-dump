'use strict';

// EXP-413. Check whether off-surface boundary positions follow local strip parameters.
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
function errors(f,s,vals) {
  if(s.type!=='bspline')return {unsupported:f.vertexCount};
  const c={},deviation=[],marked=new Set(f.edgeAnnotations.filter(e=>e.id).flatMap(e=>e.vertices.map(j=>key(f,j))));
  const neighbours=Array.from({length:f.vertexCount},()=>new Set());
  for(let k=0;k+2<f.triangleIndices.length;k+=3){
    const ii=[f.triangleIndices[k],f.triangleIndices[k+1],f.triangleIndices[k+2]];
    for(const j of ii)for(const h of ii)if(j!==h)neighbours[j].add(h);
  }
  for(let j=0;j<f.vertexCount;j++){
    const [u,v]=vals[j],p=xyz(f,j);
    let q;
    try{q=surfaceEval(s,u,v).p;}catch{continue;}
    const dist=Math.hypot(...p.map((x,k)=>x-q[k]));
    if(dist<=1e-5)continue;
    count(c,'offSurface');
    const ix=[...neighbours[j]].filter(h=>!marked.has(key(f,h)));
    if(!ix.length)continue;
    count(c,'nonBoundaryNeighbour');
    for (let a=0;a<2;a++){
      const axis=a?'V':'U',p0=vals[j][a];
      count(c,axis+'ExactNeighbour',Number(ix.some(h=>vals[h][a]===p0)));
      count(c,axis+'CloseNeighbour',Number(ix.some(h=>Math.abs(vals[h][a]-p0)<=1e-7)));
      const shifted=vals[(j+1)%f.vertexCount][a];
      count(c,axis+'ShiftedExactNeighbour',Number(ix.some(h=>h!==((j+1)%f.vertexCount)&&vals[h][a]===shifted)));
    }
    count(c,'eitherAxisExactNeighbour',Number(ix.some(h=>vals[h][0]===u || vals[h][1]===v)));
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
