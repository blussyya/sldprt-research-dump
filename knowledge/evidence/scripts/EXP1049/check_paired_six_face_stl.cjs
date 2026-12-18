'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const {nativeQuad} = require('../EXP1045/check_native_quad_tuples.cjs');

const [reader, ...roots] = process.argv.slice(2).map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const H = require(reader + '/src/container/history');
const {build} = require(reader + '/src/brep/native');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const hash = b => createHash('sha256').update(b).digest('hex');
const TEMPLATE = [[2, 3, 1], [1, 3, 0]];

function nativeTriangles(file) {
  const streams = P.streams(file, codec);
  const hist = H.saved(Object.keys(streams), k => streams[k]);
  const saveCode = hist.version ?? hist.history.at(-1)?.version ?? 0;
  const native = Object.fromEntries(Object.entries(streams).filter(([k]) =>
    !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const cfg = P.extractPrimary(file, native, codec);
  const m = build(P.assemble(native, cfg.name, codec, {}).parsed);
  if (m.bodies.length !== 1 || m.faces.length !== 6) return null;
  const faces = m.faces.map(f => nativeQuad(m, f));
  if (!faces.every(Boolean)) return null;
  const swapped = [...faces.slice(0, 4), faces[5], faces[4]];
  const vertices = (f, cast) => TEMPLATE.map(t =>
    t.map(i => f.points[i].map(v => Math.fround((cast ? Math.fround(v) : v) * 1000))));
  return {saveCode, triangles: swapped.flatMap(f => vertices(f, false)),
          castMetresFirst: swapped.flatMap(f => vertices(f, true)),
          noSwap: faces.flatMap(f => vertices(f, false))};
}

function normal([a, b, c], zeroSign) {
  const u = b.map((x, i) => x - a[i]), v = c.map((x, i) => x - a[i]);
  const k = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const r = Math.hypot(...k);
  return k.map(x => {
    const y = x / r;
    return zeroSign && y === 0 ? 0 : y;
  });
}

function payload(triangles, zeroSign) {
  const b = Buffer.alloc(4 + 50 * triangles.length);
  b.writeUInt32LE(triangles.length, 0);
  for (const [i, t] of triangles.entries()) {
    const a = 4 + 50 * i;
    const values = [...normal(t, zeroSign), ...t.flat()];
    values.forEach((v, j) => b.writeFloatLE(v, a + 4 * j));
  }
  return b;
}

function positionsMatch(actual, predicted) {
  if (actual.length !== predicted.length) return false;
  for (let a = 4; a < actual.length; a += 50) {
    if (!actual.subarray(a + 12, a + 48).equals(predicted.subarray(a + 12, a + 48))) return false;
  }
  return true;
}

function check(file, reference) {
  const r = nativeTriangles(file);
  if (!r) return null;
  const expectedCount = r.triangles.length;
  const n = reference.length >= 84 ? reference.readUInt32LE(80) : -1;
  const head = {file: hash(file), stl: hash(reference), code: r.saveCode, triangles: n};
  if (n !== expectedCount || reference.length !== 84 + 50 * n) {
    return { ...head, comparable: false };
  }
  // These are the two save codes of the existing box exports in EXP-160.
  const tested = r.saveCode === 4700 || r.saveCode === 15000;
  const actual = reference.subarray(80);
  const cross = payload(r.triangles, false), plusZero = payload(r.triangles, true);
  const expected = tested ? (r.saveCode === 4700 ? plusZero : cross) : null;
  const out = {...head, comparable: true, tested,
    orderedVertices: positionsMatch(actual, cross),
    verticesIfMetresRoundedFirst: positionsMatch(actual, payload(r.castMetresFirst, false)),
    verticesWithoutFinalSwap: positionsMatch(actual, payload(r.noSwap, false)),
    crossPayloadExact: cross.equals(actual), forcePositiveZeroPayloadExact: plusZero.equals(actual),
    payloadExact: expected === null ? null : expected.equals(actual),
    predictedPayload: expected === null ? null : hash(expected), storedPayload: hash(actual)};
  return out;
}

const keys = new Set();
const records = [];
let errors = 0;
for (const root of roots) {
  for (const n of fs.readdirSync(root, {recursive: true}).sort()) {
    if (!/\.sldprt$/i.test(n) || n.split(path.sep).includes('not-a-part')) continue;
    const p = path.join(root, n), dir = path.dirname(p);
    const reference = path.parse(p).name.toLowerCase() + '.stl';
    const companion = fs.readdirSync(dir).find(x => x.toLowerCase() === reference);
    if (!companion) continue;
    const b = fs.readFileSync(p), stl = fs.readFileSync(path.join(dir, companion));
    const key = hash(b) + '/' + hash(stl);
    if (keys.has(key)) continue;
    keys.add(key);
    try {
      const row = check(b, stl);
      if (row) records.push(row);
    } catch (e) {
      errors++;
    }
  }
}
console.log(JSON.stringify({paired: keys.size, errors, records: records.sort((a,b)=>
  a.file.localeCompare(b.file) || a.stl.localeCompare(b.stl))}, null, 1));
