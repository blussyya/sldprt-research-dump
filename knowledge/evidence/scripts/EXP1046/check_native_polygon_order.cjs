'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');

const [reader, ...roots] = process.argv.slice(2).map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const H = require(reader + '/src/container/history');
const {build} = require(reader + '/src/brep/native');
const {parseSLDPRT} = require(reader + '/src/display');
const G = require(reader + '/src/geom/eval');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const {sub, dot, norm, cross, dist} = G;
const faceTolerance = 20e-9;
const key = a => a.map(x => Math.fround(x) || 0).join(',');
const group = a => a.map(key).sort().join('/');
const max = a => Math.max(0, ...a);
function angle(x, c, y) {
  const u = sub(x, c), v = sub(y, c);
  return Math.atan2(norm(cross(u, v)), dot(u, v));
}
function nativePolygon(m, f) {
  if (f.surface.type !== 'plane' || f.loops.length !== 1) return null;
  const co = f.loops[0].coedges, n = co.length;
  if (n < 3 || n === 4 || n > 24) return null;
  const ES = co.map(c => {
    const e = m.edges.get(c.edge);
    if (!e || e.curve.type !== 'line' || !e.v?.every(v => m.vertices.has(v))) return null;
    return c.sense ? e.v : [e.v[1], e.v[0]];
  });
  if (ES.some(e => e === null)) return null;
  if (ES.some((e, i) => e[1] !== ES[(i + 1) % n][0])) return null;
  const V = ES.map(e => e[0]);
  if (new Set(V).size !== n) return null;
  const points = V.map(id => m.vertices.get(id).p);
  const normal = f.sameSense ? f.surface.n : f.surface.n.map(x => -x);
  const turns = points.map((p, i) => dot(cross(sub(points[(i + 1) % n], p),
                                            sub(points[(i + 2) % n], points[(i + 1) % n])), normal));
  if (!turns.every(s => s > 1e-18) && !turns.every(s => s < -1e-18)) return null;
  return {f, points, normal, n, turns: turns[0] > 0};
}
function strip(n, start){
  const r=[start];
  for(let k=1;k<n;k++)r.push((start+(k%2?1:-1)*Math.ceil(k/2)+n)%n);
  const t=[];
  for(let k=2;k<n;k++)t.push(...(k%2?[r[k-1],r[k-2],r[k]]:[r[k-2],r[k-1],r[k]]));
  return t;
}
function chooseScores(p) {
  const n = p.length, side = (a, b) => dist(p[a], p[b]);
  const scores = [];
  for (let s = 0; s < n; s++) {
    const t = strip(n, s), diag = new Map(), angles = [];
    for (let q = 0; q < t.length; q += 3) {
      const [a, b, c] = t.slice(q, q + 3);
      angles.push(angle(p[a], p[b], p[c]), angle(p[b], p[c], p[a]), angle(p[c], p[a], p[b]));
      for (const [x, y] of [[a, b], [b, c], [c, a]]) {
        if (Math.abs(x - y) === 1 || Math.abs(x - y) === n - 1) continue;
        diag.set(Math.min(x, y) + ',' + Math.max(x, y), side(x, y));
      }
    }
    const lens = [...diag.values()];
    scores.push({
      total: lens.reduce((a, b) => a + b, 0),
      squared: lens.reduce((a, b) => a + b * b, 0),
      maxDiag: Math.max(...lens),
      minAngle: Math.min(...angles),
      maxAngle: Math.max(...angles),
      prevEdge: side(s, (s + n - 1) % n),
      nextEdge: side(s, (s + 1) % n),
      cornerAngle: angle(p[(s + n - 1) % n], p[s], p[(s + 1) % n])
    });
  }
  return Object.fromEntries(Object.keys(scores[0]).map(k => {
    const v = scores.map(s => s[k]);
    const best = k === 'minAngle' ? Math.max(...v) : Math.min(...v);
    // Treat relative score differences below 1e-10 as ties.
    const bound = 1e-10 * Math.max(1e-30, Math.abs(best));
    return [k, v.flatMap((x, i) => Math.abs(x - best) <= bound ? [i] : [])];
  }));
}
function candidates(faces) {
  const idx = new Map();
  for (const N of faces) {
    const k = group(N.points);
    if (!idx.has(k)) idx.set(k, []);
    idx.get(k).push(N);
  }
  return idx;
}
function read(file, h) {
  const named = P.streams(file, codec);
  const saved = H.saved(Object.keys(named), n => named[n]);
  const code = saved.version ?? saved.history.at(-1)?.version ?? 0;
  const native = Object.fromEntries(Object.entries(named).filter(([k]) =>
    !/(DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const selected = P.extractPrimary(file, native, codec), captured = P.assemble(native, selected.name, codec, {});
  const m = build(captured.parsed);
  const polys = m.faces.map(f => nativePolygon(m, f)).filter(Boolean);
  const savedFaces = parseSLDPRT(file, codec.inflateRaw, codec.inflate).faces;
  const report = {h, code, polygons: polys.length, eligibleDisplay: 0, ambiguous: 0, noMatch: 0,
                  badDistance: 0, rows: []};
  const I = candidates(polys);
  for (const sf of savedFaces) {
    const ix = Array.from(sf.triangleIndices);
    if (ix.length < 3 || ix.length > 66 || ix.length === 6) continue;
    const points = ix.map(i => Array.from(sf.vertices.slice(3 * i, 3 * i + 3)));
    const U = new Map(points.map(p => [key(p), p]));
    if (3 * (U.size - 2) !== ix.length) continue;
    report.eligibleDisplay++;
    const K = [...U.keys()].sort().join('/');
    const options = I.get(K) ?? [];
    if (options.length > 1) { report.ambiguous++; continue; }
    if (options.length < 1) { report.noMatch++; continue; }
    const [chosen] = options;
    const order = new Map(chosen.points.map((p, i) => [key(p), i]));
    const ids = points.map(p => order.get(key(p)));
    const error = max(points.map((p, i) => dist(chosen.points[ids[i]], p)));
    if (error > faceTolerance) { report.badDistance++; continue; }
    const rawIds = Array.from({length:sf.vertexCount},(_,i)=>
      order.get(key(Array.from(sf.vertices.slice(3*i,3*i+3)))) ?? -1);
    const startOptions=[];
    for(let k=0;k<chosen.n;k++)if(ids.join(',')===strip(chosen.n,k).join(','))startOptions.push(k);
    const floatBits = points.every((p, i) => p.every((x, j) => Object.is(x, Math.fround(chosen.points[ids[i]][j]))));
    report.rows.push({native: chosen.f.id, raw: sf.metadata?.rawId ?? null, n:chosen.n, error,
                      winding:chosen.turns, floatBits, savedIndices: ids, stripStarts:rawIds,
                      stripLengths:sf.stripLengths,startOptions,nativeCandidates:chosen.n>3?chooseScores(chosen.points):{}});
  }
  return report;
}
const studied = new Set();
const files = [];
let skipped = 0;
for (const root of roots) {
  for (const item of fs.readdirSync(root, {recursive: true}).sort()) {
    if (!/\.sldprt$/i.test(item) || item.split(path.sep).includes('not-a-part')) continue;
    const b = fs.readFileSync(path.join(root, item));
    const h = createHash('sha256').update(b).digest('hex');
    if (studied.has(h)) continue;
    studied.add(h);
    try {
      const value = read(b, h);
      files.push(value);
    } catch (e) {
      skipped++;
      files.push({h, status: e.constructor.name});
    }
  }
}
console.log(JSON.stringify({skipped, files: files.sort((a, b) => a.h.localeCompare(b.h))}));
