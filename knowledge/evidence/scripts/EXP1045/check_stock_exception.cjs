'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {nativeQuad, read} = require('./check_native_quad_tuples.cjs');

const [reader, file] = process.argv.slice(2).map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const X = require(reader + '/src/parasolid/xt');
const {build} = require(reader + '/src/brep/native');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};

const raw = fs.readFileSync(file);
const h = createHash('sha256').update(raw).digest('hex');
assert(h.startsWith('2300f35c'));
const S = P.streams(raw, codec);
const quads = read(raw, h);
function corners(suffix) {
  const keys = Object.keys(S).filter(k => k.endsWith('Config-0-' + suffix));
  assert.equal(keys.length, 1);
  const partition = P.sections(S[keys[0]], 0, codec).out.find(r => r.kind === 'partition');
  assert(partition);
  const m = build(X.parse(partition.body, true));
  return new Map(m.faces.map(f => nativeQuad(m, f)).filter(Boolean).map(q => [q.f.id, q.V]));
}
const before = corners('StockBodies');
const after = corners('Partition');
const canon = t => {
  const i = t.indexOf(Math.min(...t));
  return [t[i], t[(i + 1) % 3], t[(i + 2) % 3]].join(',');
};
const tris = x => [canon(x.slice(0, 3)), canon(x.slice(3))].sort().join('/');
const diag = x => x.slice(0, 3).filter(k => x.slice(3).includes(k)).sort().join(',');
const rows = [];
for (const r of quads.rows) {
  const A = before.get(r.native), B = after.get(r.native);
  if (!A || !B) continue;
  const order = A.map(v => B.indexOf(v));
  assert.equal(new Set(order).size, 4);
  assert(order.every(i => i >= 0));
  const stock = [2, 3, 1, 1, 3, 0].map(i => order[i]);
  const restored = [1, 0, 2, 4, 3, 5].map(i => stock[i]);
  rows.push({face: r.native, stockCornersInFinalOrder: order, reversedStockTuple: restored,
             savedTuple: r.savedIndices, sameDiagonal: diag(restored) === diag(r.savedIndices),
             sameWinding: tris(restored) === tris(r.savedIndices),
             sameTuple: restored.join(',') === r.savedIndices.join(',')});
}
console.log(JSON.stringify({file: h, rows}, null, 1));
