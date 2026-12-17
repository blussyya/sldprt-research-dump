'use strict';

// EXP-405. Check local rounding and projection on the native B-spline.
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
const scratch = Buffer.alloc(4);
const norm = x => Math.hypot(...x);
const dot = (a,b) => a.reduce((sum,x,j)=>sum+x*b[j],0);
const sub = (a,b) => a.map((x,j)=>x-b[j]);
function f32step(x, dir) {
  if (x===0) return dir * 2**-149;
  scratch.writeFloatLE(x);
  const bits=scratch.readUInt32LE(0);
  scratch.writeUInt32LE(bits + (x>0 ? dir : -dir));
  return scratch.readFloatLE(0);
}
function test(s,u,v) {
  try {
    const t=surfaceEval(s,u,v);
    return [t.p,t.du,t.dv].every(x=>x?.length===3&&x.every(Number.isFinite))?t:null;
  } catch {return null;}
}
function errors(f, s, vals) {
  const c={}, max={deltaU:0,deltaV:0,localF32Metres:0,projectedErrorMetres:0};
  if (s.type!=='bspline') return {unsupported:f.vertexCount};
  for (let i=0;i<f.vertexCount;i++) {
    const [u,v]=vals[i], x=Array.from(f.vertices.slice(3*i,3*i+3));
    let y=test(s,u,v);
    if (!y) {count(c,'failedInitial'); continue;}
    count(c,'evaluated');
    const direct=norm(sub(y.p,x));
    count(c,'directNear1um',Number(direct<=1e-6));
    count(c,'directNear10um',Number(direct<=1e-5));
    let box=direct;
    for(const a of [-1,0,1]) for(const b of [-1,0,1]) {
      const U=a?(u+f32step(u,a))/2:u,V=b?(v+f32step(v,b))/2:v;
      const z=test(s,U,V);
      if(z) {
        box=Math.min(box,norm(sub(z.p,x)));
        max.localF32Metres=Math.max(max.localF32Metres,norm(sub(z.p,y.p)));
      }
    }
    for(const [n,t] of [['1um',1e-6],['10um',1e-5]]) {
      count(c,'f32CornersNear'+n,Number(box<=t));
    }
    let err=direct, U=u, V=v;
    for(let j=0;j<12&&err>1e-10;j++){
      const d=sub(x,y.p), p=dot(y.du,y.du), q=dot(y.du,y.dv), r=dot(y.dv,y.dv);
      const h=dot(y.du,d), k=dot(y.dv,d), Q=p*r-q*q;
      if(!Number.isFinite(Q)||Q<=1e-30)break;
      const a=(h*r-k*q)/Q, b=(k*p-h*q)/Q;
      let accepted=false;
      for(let d=1;d>=1/128;d/=2){
        const s1=U+d*a,s2=V+d*b,z=test(s,s1,s2);
        if(!z)continue;
        const e=norm(sub(z.p,x));
        if(e>=err)continue;
        U=s1;V=s2;y=z;err=e;accepted=true;break;
      }
      if(!accepted)break;
    }
    count(c,'projectedNear1um',Number(err<=1e-6));
    count(c,'projectedNear10um',Number(err<=1e-5));
    count(c,'rescuedFromOver10um',Number(direct>1e-5 && err<=1e-6));
    count(c,'stillOver10um',Number(err>1e-5));
    max.deltaU=Math.max(max.deltaU,Math.abs(U-u));
    max.deltaV=Math.max(max.deltaV,Math.abs(V-v));
    max.projectedErrorMetres=Math.max(max.projectedErrorMetres,err);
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
