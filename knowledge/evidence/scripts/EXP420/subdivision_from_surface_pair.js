'use strict';

// EXP-420. Check whether the saved surface parameters select the chord subdivision.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, arrays, footers, out] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { surfaceEval, curveProject, curvePoint, curveTangent } = require(path.join(reader, 'src/geom/eval'));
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
function errors(f,nf,vals,model) {
  const s=nf.surface;
  if(s.type!=='bspline')return {unsupported:f.vertexCount};
  const coords=new Map(),evaluated=new Map(),err=new Map(),targets=new Set(),labels=new Map(),adjacent=new Map();
  for(let i=0;i<f.vertexCount;i++){
    const p=xyz(f,i),k=key(f,i),[u,v]=vals[i];
    let q;
    try{q=surfaceEval(s,u,v).p;}catch{continue;}
    const d=Math.hypot(...sub(p,q));
    if(!Number.isFinite(d))continue;
    if(!coords.has(k)){coords.set(k,p);evaluated.set(k,q);}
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
      if(err.get(q)<=1e-6)return q;
      seen.add(q);
      const next=[...(edge.get(q)??[])].filter(k=>k!==p);
      if(next.length!==1)return null;
      p=q;q=next[0];
    }
    return null;
  }
  const edges=new Map(nf.loops.flatMap(l=>l.coedges.map(x=>model.edges.get(x.edge))).map(x=>[x.displayId,x]));
  const cache=new Map(), max={paramPredictionMetres:0,geometricPredictionMetres:0,curveGapMetres:0};
  const dot=(a,b)=>a.reduce((s,x,k)=>s+x*b[k],0);
  const interp=(p,q,t)=>p.map((x,j)=>x+(q[j]-x)*t);
  function project(e,k) {
    const tag=[e.id,k].join('|');
    if(cache.has(tag))return cache.get(tag);
    const p=coords.get(k);let q=null;
    try {
      const r=curveProject(e.curve,p);
      if(Number.isFinite(r.d)&&r.d<=1e-6)q=r;
    }catch{}
    cache.set(tag,q);
    return q;
  }
  for(const k of targets){
    const p=coords.get(k), qa=evaluated.get(k);
    let best=null;
    for(const id of labels.get(k)??[]){
      const edge=adjacent.get(id),ends=[...(edge.get(k)??[])];
      if(ends.length!==2||!edges.has(id))continue;
      const ab=ends.map(x=>anchor(edge,k,x));
      if(!ab.every(x=>x&&coords.has(x)))continue;
      const e=edges.get(id), ps=ab.map(x=>coords.get(x)), d=chord(p,...ps);
      if(d>1e-6||(best&&best.d<=d))continue;
      const t=ab.map(k=>project(e,k));
      if(!t.every(x=>x))continue;
      best={d,e,t,ps};
    }
    if(!best){count(c,'unjoined');continue;}
    const {e,t:[A,B],ps:[a,b]}=best, D=sub(b,a),s2=dot(D,D);
    if(!(s2>0)||A.t===B.t)continue;
    const fit=dot(sub(p,a),D)/s2,L=Math.min(A.t,B.t),H=Math.max(A.t,B.t);
    let t=A.t+fit*(B.t-A.t),q=curvePoint(e.curve,t);
    let residual=Math.hypot(...sub(qa,q));
    for(let i=0;i<12;i++){
      const d=curveTangent(e.curve,t), bot=dot(d,d);
      if(!(bot>0))break;
      const dt=dot(sub(qa,q),d)/bot;
      if(!Number.isFinite(dt)||!dt)break;
      let accepted=false;
      for(let h=1;h>=1/32;h/=2){
        const tp=Math.min(H,Math.max(L,t+h*dt)),qp=curvePoint(e.curve,tp);
        const r=Math.hypot(...sub(qa,qp));
        if(r>=residual)continue;
        t=tp;q=qp;residual=r;accepted=true;break;
      }
      if(!accepted)break;
    }
    count(c,'tested');
    count(c,'surfaceEvaluatedPointWithin1umOfEdge',Number(residual<=1e-6));
    max.curveGapMetres=Math.max(max.curveGapMetres,residual);
    const fractions={parameter:(t-A.t)/(B.t-A.t),geometric:dot(sub(q,a),D)/s2,
                     surfacePoint:dot(sub(qa,a),D)/s2};
    for(const [m,x] of Object.entries(fractions)){
      const C=interp(a,b,x),dd=Math.hypot(...sub(C,p));
      count(c,m+'Near1um',Number(dd<=1e-6));
      count(c,m+'Near10nm',Number(dd<=1e-8));
      count(c,m+'ExactF32',Number(C.every((y,j)=>Math.fround(y)===p[j])));
      if(m==='parameter')max.paramPredictionMetres=Math.max(max.paramPredictionMetres,dd);
      if(m==='geometric')max.geometricPredictionMetres=Math.max(max.geometricPredictionMetres,dd);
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
