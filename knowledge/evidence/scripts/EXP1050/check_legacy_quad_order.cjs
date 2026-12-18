'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');
const {nativeQuad} = require('../EXP1045/check_native_quad_tuples.cjs');
const [reader, root] = process.argv.slice(2).map(p => path.resolve(p));

const P = require(reader + '/src/parasolid/partition');
const X = require(reader + '/src/parasolid/xt');
const H = require(reader + '/src/container/history');
const {build} = require(reader + '/src/brep/native');
const {parseSLDPRT} = require(reader + '/src/display');
const {dist} = require(reader + '/src/geom/eval');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const selected = new Set(['3a1007ea', '77b81e1c', 'ab35db15']);
const key = a => a.map(x => Math.fround(x) || 0).join(',');
const cloud = ps => ps.map(key).sort().join('/');
const tuple = [2, 3, 1, 1, 3, 0];

function witness(file, h) {
  const all = P.streams(file, codec);
  const info = H.saved(Object.keys(all), k => all[k]);
  const code = info.version ?? info.history.at(-1)?.version ?? 0;
  const native = Object.fromEntries(Object.entries(all).filter(([k]) =>
    !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  assert(Object.keys(native).every(k => !/(?:^|\/)Config-\d+-Partition$/.test(k)));
  const section = P.legacyBody(native);
  if (!section) return {file: h, code, read: 'no body'};
  const p = X.parse(section.inner, true, {});
  assert(!p.error);
  const body = build(p);
  const quads = body.faces.map(f => nativeQuad(body, f)).filter(Boolean);
  const ix = new Map();
  for (const q of quads) {
    const k = cloud(q.points);
    if (!ix.has(k)) ix.set(k, []);
    ix.get(k).push(q);
  }
  const faces = parseSLDPRT(file, codec.inflateRaw, codec.inflate).faces;
  const rows = [];
  for (const f of faces) {
    if (f.triangleIndices.length !== 6) continue;
    const points = Array.from(f.triangleIndices, j => Array.from(f.vertices.slice(3 * j, 3 * j + 3)));
    const unique = new Map(points.map(a => [key(a), a]));
    if (unique.size !== 4) continue;
    const c = ix.get([...unique.keys()].sort().join('/')) ?? [];
    if (c.length !== 1) continue;
    const [q] = c;
    const ids = points.map(a => q.points.findIndex(b => key(a) === key(b)));
    assert(ids.every(i => i >= 0));
    const d = Math.max(...points.map((a, i) => dist(a, q.points[ids[i]])));
    if (d > 20e-9) continue;
    const exact = points.every((a, i) =>
      a.every((v, j) => Object.is(v, Math.fround(q.points[ids[i]][j]))));
    const k = ids.slice(0, 3).filter(i => ids.slice(3).includes(i)).sort().join(',');
    const offsets = [0, 1, 2, 3].filter(i => tuple.map(x => (x + i) % 4).join(',') === ids.join(','));
    rows.push({face: q.f.id, errorMetres: d, exact, tuple: ids, exactTemplate: offsets.includes(0),
               diagonal13: k === '1,3', measuredRotation: offsets});
  }
  return {file: h, code, read: section.kind, nativeFaces: body.faces.length, nativeQuads: quads.length,
          savedFaces: faces.length, rows};
}
const found = [];
for (const n of fs.readdirSync(root, {recursive: true}).sort()) {
  if (!/\.sldprt$/i.test(n)) continue;
  const raw = fs.readFileSync(path.join(root, n));
  const h = createHash('sha256').update(raw).digest('hex');
  if (selected.delete(h.slice(0, 8))) found.push(witness(raw, h));
}
assert(!selected.size);
console.log(JSON.stringify(found.sort((a, b) => a.file.localeCompare(b.file)), null, 1));
