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
const bool = n => Number(n);
const key = a => a.map(x => Math.fround(x) || 0).join(',');
const group = a => a.map(key).sort().join('/');
const compare = (a, b) => {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i];
  return 0;
};
const canon = t => {
  const i = t.indexOf(Math.min(...t));
  return [t[i], t[(i + 1) % 3], t[(i + 2) % 3]].join(',');
};
const max = a => Math.max(0, ...a);
function angle(x, c, y) {
  const u = sub(x, c), v = sub(y, c);
  return Math.atan2(norm(cross(u, v)), dot(u, v));
}
function nativeQuad(m, f) {
  if (f.surface.type !== 'plane' || f.loops.length !== 1) return null;
  const co = f.loops[0].coedges;
  if (co.length !== 4) return null;
  const ES = co.map(c => {
    const x = m.edges.get(c.edge);
    if (!x || x.curve.type !== 'line' || !x.v?.every(v => m.vertices.has(v))) return null;
    return c.sense ? x.v : [x.v[1], x.v[0]];
  });
  if (ES.some(e => e === null)) return null;
  if (ES.some((e, i) => e[1] !== ES[(i + 1) % 4][0])) return null;
  const V = ES.map(e => e[0]);
  if (new Set(V).size !== 4) return null;
  const points = V.map(id => m.vertices.get(id).p);
  const n = f.sameSense ? f.surface.n : f.surface.n.map(x => -x);
  const turns = points.map((p, i) => dot(cross(sub(points[(i + 1) % 4], p),
                                             sub(points[(i + 2) % 4], points[(i + 1) % 4])), n));
  if (!turns.every(s => s > 1e-18) && !turns.every(s => s < -1e-18)) return null;
  const A = dist(points[0], points[2]), B = dist(points[1], points[3]);
  const aspect = (Math.abs(A - B) > 1e-12) ? bool(A > B) : -1;
  const ac = angle(points[0], points[1], points[2]) + angle(points[2], points[3], points[0]);
  const delaunay = Math.abs(ac - Math.PI) > 1e-10 ? bool(ac > Math.PI) : -1;
  const ord = V.map((id, i) => [id, i]).sort((a, b) => a[0] - b[0]);
  const xyz = points.map((p, i) => [p, i]).sort((a, b) => compare(a[0], b[0]));
  const axis = f.surface.x, side = cross(f.surface.n, axis);
  const local = points.map((p, i) => [[dot(p, axis), dot(p, side)], i])
      .sort((a, b) => compare(a[0], b[0]));
  return {f, V, points, n, winding: turns.every(s => s > 0), predicted: {
    firstFin: 0, nextFin: 1, lowestVertex: ord[0][1] % 2,
    highestVertex: ord[3][1] % 2, lowestWorld: xyz[0][1] % 2, highestWorld: xyz[3][1] % 2,
    lowestChart: local[0][1] % 2, highestChart: local[3][1] % 2,
    shorter: aspect, longer: aspect < 0 ? -1 : 1 - aspect, delaunay
  }};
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
  const quads = m.faces.map(f => nativeQuad(m, f)).filter(Boolean);
  const savedFaces = parseSLDPRT(file, codec.inflateRaw, codec.inflate).faces;
  const report = {h, code, nativeFaces: m.faces.length, quads: quads.length, savedFaces: savedFaces.length,
                  eligibleDisplay: 0, ambiguous: 0, noMatch: 0, badDistance: 0, matched: 0, exactFloat32Bits: 0, exactTupleOrder: 0, rows: []};
  const I = candidates(quads);
  for (const sf of savedFaces) {
    if (sf.triangleIndices.length !== 6) continue;
    const ix = Array.from(sf.triangleIndices);
    const points = ix.map(i => Array.from(sf.vertices.slice(3 * i, 3 * i + 3)));
    const U = new Map(points.map(p => [key(p), p]));
    if (U.size !== 4) continue;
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
    report.matched++;
    const floatBits = points.every((p, i) => p.every((x, j) => Object.is(x, Math.fround(chosen.points[ids[i]][j]))));
    report.exactFloat32Bits += bool(floatBits);
    const template = '2,3,1,1,3,0';
    const exact = ids.join(',') === template;
    report.exactTupleOrder += bool(exact);
    const next = ids.slice(3);
    const common = ids.slice(0, 3).filter(i => next.includes(i)).sort();
    const diag = common.join(',') === '0,2' ? 0 : common.join(',') === '1,3' ? 1 : -1;
    const oriented = [points.slice(0, 3), points.slice(3)].map(p =>
      dot(cross(sub(p[1], p[0]), sub(p[2], p[0])), chosen.n) > 0);
    const predictions = diag < 0 ? [] : diag === 0 ? [[0, 1, 2], [0, 2, 3]] : [[0, 1, 3], [1, 2, 3]];
    if (!chosen.winding) predictions.forEach(t => [t[1], t[2]] = [t[2], t[1]]);
    const actual = [ids.slice(0, 3), ids.slice(3)];
    const expectedSet = predictions.map(canon).sort(), actualSet = actual.map(canon).sort();
    report.rows.push({native: chosen.f.id, raw: sf.metadata?.rawId ?? null, diag, error, exact, floatBits,
                      oriented, predicted:chosen.predicted, savedIndices: ids,
                      nativeSurfaceAgrees: expectedSet.join('/') === actualSet.join('/')});
  }
  return report;
}
module.exports = {nativeQuad, read};

if (require.main === module) {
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
}
