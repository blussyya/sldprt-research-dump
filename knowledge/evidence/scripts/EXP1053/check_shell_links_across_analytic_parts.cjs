'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const [reader, ...roots] = process.argv.slice(2).map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const H = require(reader + '/src/container/history');
const {build} = require(reader + '/src/brep/native');
const D = require(reader + '/src/display');
const {surfaceDistance} = require(reader + '/src/geom/eval');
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
  const map = new Map();
  for (const f of m.faces) {
    if (!map.has(f.displayId)) map.set(f.displayId, []);
    map.get(f.displayId).push(f);
  }
  const d = D.parseSLDPRT(file, codec.inflateRaw, codec.inflate);
  const status = {missingTag:0, ambiguousId:0, unavailableId:0, unsupported:0, geometryMismatch:0};
  const observed = [];
  let maxError = 0;
  for (const f of d.faces) {
    if (!f.metadata) { status.missingTag++; continue; }
    const candidates = map.get(f.metadata.rawId) ?? [];
    if (!candidates.length) { status.unavailableId++; continue; }
    if (candidates.length !== 1) { status.ambiguousId++; continue; }
    const [modelFace] = candidates;
    if (!analytic.has(modelFace.surface.type)) { status.unsupported++; continue; }
    const error = verifyGeometry(f, modelFace.surface);
    if (error === null) { status.geometryMismatch++; continue; }
    maxError = Math.max(maxError, error);
    observed.push(modelFace.id);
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
