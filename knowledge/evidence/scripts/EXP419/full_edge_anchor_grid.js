'use strict';

// EXP-419. Fit one complete edge and predict the bits on a different edge.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, arrays, footers, out] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { surfaceEval, curveProject, curvePoint, curveRange } = require(path.join(reader, 'src/geom/eval'));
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
  const coords=new Map(),err=new Map(),targets=new Set(),labels=new Map(),adjacent=new Map();
  for(let i=0;i<f.vertexCount;i++){
    const p=xyz(f,i),k=key(f,i),[u,v]=vals[i];
    let q;
    try{q=surfaceEval(s,u,v).p;}catch{continue;}
    const d=Math.hypot(...sub(p,q));
    if(!Number.isFinite(d))continue;
    if(!coords.has(k))coords.set(k,p);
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
  const wanted=new Map();
  for(const p of targets){
    let best=null;
    for(const id of labels.get(p)??[]){
      const edge=adjacent.get(id),ends=[...(edge.get(p)??[])];
      if(ends.length!==2||!edges.has(id))continue;
      const ab=ends.map(x=>anchor(edge,p,x));
      if(!ab.every(k=>k&&coords.has(k)))continue;
      const d=chord(coords.get(p),...ab.map(x=>coords.get(x)));
      if(!best||d<best.d)best={d,ab,id};
    }
    if(!best||best.d>1e-6)continue;
    const {ab,id}=best;
    wanted.set(id+'|'+ab.slice().sort().join('|'),[id,ab]);
  }
  const byEdge=new Map(), cOut={};
  for(const [id,ab] of wanted.values()){
    const e=edges.get(id);
    if(e.curve.type!=='bspline')continue;
    if(!byEdge.has(id))byEdge.set(id,{e,chords:[],points:new Map()});
    const t=byEdge.get(id);
    t.chords.push(ab);
    for(const k of ab){
      if(t.points.has(k))continue;
      const p=coords.get(k);
      let v;
      try{
        v=curveProject(e.curve,p);
        if(!Number.isFinite(v.d)||v.d>1e-6)continue;
      }catch{continue;}
      t.points.set(k,{p,t:v.t});
    }
  }
  const paths=[...byEdge.values()].filter(r=>r.chords.length>=100).sort((a,b)=>a.e.displayId-b.e.displayId);
  if(paths.length<2)return {c:cOut};
  const ref=paths[0],refData=[...ref.points.values()].sort((a,b)=>a.t-b.t);
  const start=curveRange(ref.e.curve)[0],sample=refData.slice(0,32);
  const prefix=new Set(sample);
  const deltas=ref.chords.filter(ab=>ab.every(k=>prefix.has(ref.points.get(k))))
                 .map(x=>x.map(p=>ref.points.get(p).t)).map(([a,b])=>Math.abs(a-b)).sort((a,b)=>a-b);
  const initial=deltas[Math.floor(deltas.length/2)];
  let x=0,y=0;
  for(const p of sample){
    const k=Math.round((p.t-start)/initial);
    x+=k*(p.t-start);y+=k*k;
  }
  const h=x/y;
  if(!Number.isFinite(h)||h<=0)throw Error('Cannot estimate the step');
  const storage=Buffer.alloc(4);
  function nextFloat(x,dir){
    if(x===0)return dir*2**-149;
    storage.writeFloatLE(x);
    storage.writeUInt32LE(storage.readUInt32LE(0)+(x>0?dir:-dir));
    return storage.readFloatLE(0);
  }
  const bounds=(x)=>[(x+nextFloat(x,-1))/2,(x+nextFloat(x,1))/2];
  const fit=(epsilon)=>{
    let lo=h-1e-9,hi=h+1e-9,skipped=0;
    const l0=lo,r0=hi;
    for(const x of sample){
      const n=Math.round((x.t-start)/h);
      for(let k=0;k<3;k++){
        const f=u=>curvePoint(ref.e.curve,start+u*n)[k];
        const low=f(l0), high=f(r0), up=low<=high,mid=f((l0+r0)/2);
        if(mid<Math.min(low,high)||mid>Math.max(low,high)){skipped++;continue;}
        const [m0,m1]=bounds(x.p[k]),b0=m0-epsilon,b1=m1+epsilon;
        if(Math.max(low,high)<b0||Math.min(low,high)>b1)return null;
        const find=(target)=>{
          let l=l0,r=r0;
          for(let j=0;j<46;j++){
            const c=(l+r)/2, v=f(c);
            if(up?v<target:v>target)l=c;else r=c;
          }
          return (l+r)/2;
        };
        if(up){
          if(low<b0)lo=Math.max(lo,find(b0));
          if(high>b1)hi=Math.min(hi,find(b1));
        }else{
          if(low>b1)lo=Math.max(lo,find(b1));
          if(high<b0)hi=Math.min(hi,find(b0));
        }
        if(lo>hi)return null;
      }
    }
    return {lo,hi,skipped};
  };
  const initialLength=sample.length;
  sample.splice(0,sample.length,...refData);
  const exact=fit(0),slack=[];
  for(const e of [1e-12,1e-11,1e-10,5e-10,1e-9,5e-9,1e-8]){
    const fitResult=fit(e);
    if(fitResult){slack.push({eps:e,...fitResult});break;}
  }
  const result=exact??slack[0], alt=result?(result.lo+result.hi)/2:h;
  const results=[];
  for(const r of paths){
    const s0=curveRange(r.e.curve)[0], train=new Set(r===ref?sample:[]);
    const metrics={training:0,trainingOldExact:0,trainingAdjustedExact:0,checked:0,oldExact:0,adjustedExact:0,exactNativeEndpoint:0,exactWithEndpoint:0,within100nm:0,maxErrorMetres:0};
    for(const p of r.points.values()){
      const j=Math.round((p.t-s0)/h),a=curvePoint(r.e.curve,s0+h*j),b=curvePoint(r.e.curve,s0+alt*j);
      const old=a.every((x,k)=>Math.fround(x)===p.p[k]), updated=b.every((x,k)=>Math.fround(x)===p.p[k]);
      if(train.has(p)){
        metrics.training++;
        metrics.trainingOldExact+=old;
        metrics.trainingAdjustedExact+=updated;
      }else{
        metrics.checked++;
        metrics.oldExact+=old;
        metrics.adjustedExact+=updated;
        const nearEnd=(r.e.v??[]).map(id=>model.vertices.get(id)?.p)
                  .some(q=>q&&q.every((x,k)=>Math.fround(x)===p.p[k]));
        metrics.exactNativeEndpoint+=nearEnd;
        metrics.exactWithEndpoint+=updated||nearEnd;
        const err=Math.hypot(...sub(b,p.p));
        metrics.within100nm+=err<=1e-7;
        metrics.maxErrorMetres=Math.max(metrics.maxErrorMetres,err);
      }
    }
    results.push({edge:r.e.displayId,...metrics});
  }
  count(cOut,'facesAnalysed');count(cOut,'trainingFitsAllIntervals',Number(exact!==null));
  for(const r of results.filter(v=>v.checked)){count(cOut,'otherEdgeAnchors',r.checked);count(cOut,'otherEdgeExact',r.adjustedExact);count(cOut,'otherEdgeExactIncludingEnd',r.exactWithEndpoint);}
  return {c:cOut,step:h,adjustedStep:alt,initialLength,training:sample.length,exactInterval:exact,slack,results};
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
