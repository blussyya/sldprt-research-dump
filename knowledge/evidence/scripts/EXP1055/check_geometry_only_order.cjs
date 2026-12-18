'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const useBounds = process.argv.includes('--plane-bounds');
const [reader, ...roots] = process.argv.slice(2).filter(x=>x!=='--plane-bounds').map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const H = require(reader + '/src/container/history');
const {build} = require(reader + '/src/brep/native');
const D = require(reader + '/src/display');
const G = require(reader + '/src/geom/eval');
const {surfaceDistance,curvePoint,sub}=G;
const {edgePath}=require(reader+'/src/brep/volume');
function planeBounds(f,m) {
 const lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
 const add=p=>p.forEach((v,i)=>{lo[i]=Math.min(lo[i],v);hi[i]=Math.max(hi[i],v);});
 if(f.surface.type!=='plane')return null;
 try{
  for(const l of f.loops)for(const co of l.coedges){
   const edge=m.edges.get(co.edge);
   const curve=edge?.curve;
   if(!['line','circle','ellipse'].includes(curve?.type==='trimmed'?curve.basis?.type:curve?.type))return null;
   const {c,t0,t1}=edgePath(edge,m.vertices);
   if(!(Number.isFinite(t0)&&Number.isFinite(t1)))return null;
   add(curvePoint(c,t0));add(curvePoint(c,t1));
   if(c.type==='line')continue;
   const cos=sub(curvePoint(c,0),curvePoint(c,Math.PI));
   const sin=sub(curvePoint(c,Math.PI/2),curvePoint(c,3*Math.PI/2));
   const left=Math.min(t0,t1),right=Math.max(t0,t1);
   for(let i=0;i<3;i++)for(const shift of [0,Math.PI]){
    const theta=Math.atan2(sin[i],cos[i])+shift;
    const at=theta+2*Math.PI*Math.ceil((left-theta)/(2*Math.PI));
    if(at<=right+1e-12)add(curvePoint(c,at));
   }
  }
 }catch(e){return null;}
 if(!lo.every(Number.isFinite)||!hi.every(Number.isFinite))return null;
 return [lo,hi];
}
function inBounds(bounds, face){
 if(!bounds)return true;
 const [lo,hi]=bounds;
 for(let j=0;j<face.vertices.length;j++)if(face.vertices[j]<lo[j%3]-1e-6 || face.vertices[j]>hi[j%3]+1e-6)return false;
 return true;
}
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const analytic = new Set(['plane', 'cylinder', 'cone', 'torus', 'sphere']);
const equal = (a,b) => a.join(',') === b.join(',');

function flow(m, parsed) {
  const s = m.bodies[0].regions.filter(r => r.type === 'solid').flatMap(r => r.shells).filter(s => s.faces.length);
  if (s.length !== 1) return null;
  const N = new Map(parsed.nodes.map(n => [n.index, n]));
  const allowed = new Set(m.faces.map(f => f.id));
  let at = N.get(s[0].index)?.values.face;
  const seen = new Set(), ids = [];
  while (at && !seen.has(at)) {
    const q = N.get(at);
    if (!q || q.type !== 14 || !allowed.has(q.values.node_id)) return null;
    seen.add(at);
    ids.push(q.values.node_id);
    at = q.values.next;
  }
  return !at && ids.length === allowed.size && new Set(ids).size === ids.length ? ids : null;
}
function verifyGeometry(face, surface) {
  let error = 0;
  for (let i = 0; i + 2 < face.vertices.length; i += 3) {
    const p = Array.from(face.vertices.slice(i, i + 3));
    const r = Math.abs(surfaceDistance(surface, p).d);
    if (!Number.isFinite(r)) return null;
    error = Math.max(error, r);
    if (error > 1e-6) return null;
  }
  return error;
}
function match(file, h) {
  const all = P.streams(file, codec);
  const hist = H.saved(Object.keys(all), k => all[k]);
  const code = hist.version ?? hist.history.at(-1)?.version ?? 0;
  const native = Object.fromEntries(Object.entries(all).filter(([k]) =>
    !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const chosen = P.extractPrimary(file, native, codec);
  const parsed = P.assemble(native, chosen.name, codec, {}).parsed;
  const m = build(parsed);
  if (m.bodies.length !== 1 || !m.faces.length) return {h,code,status:'notOneBody'};
  const chain = flow(m, parsed);
  if (!chain) return {h,code,status:'noCompleteSolidShellChain'};
  if(m.faces.length>256||!m.faces.every(f=>analytic.has(f.surface.type)))
    return {h,code,status:'outOfAnalyticScope'};
  const metadata = new Map();
  const envelope=new Map(useBounds?m.faces.map(f=>[f.id,planeBounds(f,m)]):[]);
  for(const f of m.faces) {
    if(!metadata.has(f.displayId))metadata.set(f.displayId,[]);
    metadata.get(f.displayId).push(f);
  }
  const d = D.parseSLDPRT(file, codec.inflateRaw, codec.inflate);
  const status = {noTag:0,noSupport:0,ambiguousSupport:0,tagSupportAgreement:0,
                  tagSupportDifferent:0,matchedWithoutUsableTag:0,boundsRejectedCandidates:0};
  const observed = [];
  let maxError = 0;
  for(const f of d.faces){
    const first=f.vertices.slice(0,3),tail=f.vertices.slice(-3);
    const ids=f.metadata ? metadata.get(f.metadata.rawId)??[] : [];
    if(!f.metadata)status.noTag++;
    const checks=[];
    for(const q of m.faces){
      if(Math.abs(surfaceDistance(q.surface,first).d)>1e-6||Math.abs(surfaceDistance(q.surface,tail).d)>1e-6)continue;
      const error=verifyGeometry(f,q.surface);
      if(error!==null){
        if(inBounds(envelope.get(q.id),f))checks.push([q,error]);
        else status.boundsRejectedCandidates++;
      }
    }
    if(!checks.length){status.noSupport++;continue;}
    if(checks.length!==1){status.ambiguousSupport++;continue;}
    const [[chosen,error]]=checks;
    if(ids.length===1){
      if(ids[0].id===chosen.id)status.tagSupportAgreement++;
      else status.tagSupportDifferent++;
    }else status.matchedWithoutUsableTag++;
    maxError=Math.max(maxError,error);
    observed.push(chosen.id);
  }
  const matched = new Set(observed);
  const complete = matched.size === observed.length && matched.size === m.faces.length &&
                   matched.size === d.faces.length;
  const predicted = chain.filter(id => matched.has(id));
  const enumeration = m.faces.map(f => f.id);
  return {h,code,status:d.faces.length?'tested':'noSavedFaces',chain,observed,complete,maxError,
          nativeCount:m.faces.length,savedCount:d.faces.length,counts:status,
          chainMatches:observed.length>0&&equal(predicted,observed),
          enumerationMatches:observed.length>0&&equal(enumeration.filter(id=>matched.has(id)),observed),
          reverseMatches:observed.length>0&&equal(enumeration.slice().reverse().filter(id=>matched.has(id)),observed),
          descendingIdMatches:observed.length>0&&equal([...matched].sort((a,b)=>b-a),observed),
          swapLastTwoMatches:observed.length>0&&equal([...enumeration.slice(0,-2),...enumeration.slice(-2).reverse()]
            .filter(id=>matched.has(id)),observed)};
}
const found = new Set(), rows = [];
for (const root of roots) {
  for (const n of fs.readdirSync(root,{recursive:true}).sort()) {
    if (!/\.sldprt$/i.test(n) || n.split(path.sep).includes('not-a-part')) continue;
    const raw = fs.readFileSync(path.join(root,n)), h=createHash('sha256').update(raw).digest('hex');
    if (found.has(h)) continue;
    found.add(h);
    try { rows.push(match(raw,h)); }
    catch(e) { rows.push({h,status:'nativeReadError'}); }
  }
}
console.log(JSON.stringify(rows.sort((a,b)=>a.h.localeCompare(b.h))));
