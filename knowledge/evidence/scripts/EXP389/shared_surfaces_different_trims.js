'use strict';

// EXP-389. Compare the full built geometry and the saved triangles for two part files.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, dest] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { extractDisplayLists } = require(path.join(reader, 'src/display'));

const target = new Set(['e9fcd7bb', '42fd5a58']);
const hash = v => crypto.createHash('sha256').update(v).digest('hex');
const state = [];
const ordered = x => JSON.stringify(x, (_, v) => typeof v === 'bigint' ? String(v)
  : v instanceof Map ? Array.from(v) : Object.is(v, -0) ? '__negative_zero__' : v);

function vertex(values, index, grid) {
  const x = Array.from(values.slice(3 * index, 3 * index + 3));
  if (grid) return x.map(v => Math.round(v / grid)).join('/');
  const b = Buffer.allocUnsafe(12);
  for (let k = 0; k < 3; k++) b.writeFloatLE(x[k], k * 4);
  return b.toString('hex');
}

function triangles(faces, grid, mode) {
  const values = [];
  for (const f of faces) for (let i = 0; i < f.triangleIndices.length; i += 3) {
    const v = [0, 1, 2].map(j => vertex(f.vertices, f.triangleIndices[i + j], grid));
    if (mode === 'unoriented') values.push(v.sort().join(':'));
    else if (mode === 'cyclic') {
      values.push([v.join(':'), [v[1], v[2], v[0]].join(':'), [v[2], v[0], v[1]].join(':')].sort()[0]);
    } else values.push(v.join(':'));
  }
  return mode === 'stored' ? values : values.sort();
}

function overlap(a, b) {
  const remaining = new Map();
  for (const x of b) remaining.set(x, (remaining.get(x) ?? 0) + 1);
  let common = 0;
  for (const x of a) {
    const n = remaining.get(x) ?? 0;
    if (n) {
      remaining.set(x, n - 1);
      common++;
    }
  }
  return common;
}

function points(faces, grid) {
  return new Set(faces.flatMap(f => Array.from({ length: f.vertexCount }, (_, i) => vertex(f.vertices, i, grid))));
}

for (const folder of ['test files new', 'test files original', 'test files online']) {
  for (const rel of fs.readdirSync(path.join(root, folder), { recursive: true }).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const raw = fs.readFileSync(path.join(root, folder, rel));
    const sha = hash(raw);
    if (!target.delete(sha.slice(0, 8))) continue;
    const index = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps, sha + '.json.gz'))));
    const stream = index.streams.find(s => s.type === 'DisplayLists');
    const body = P.readBody(raw);
    if (body.partitions.length !== 1 || body.configuration.by === 'display' || body.parsed.error) {
      throw Error('Expected one unambiguous native partition');
    }
    const model = build(body.parsed);
    const faces = extractDisplayLists(P.streams(raw)[stream.name], false).faces;
    const native = {};
    for (const k of ['vertices', 'edges', 'faces', 'bodies']) {
      const bytes = ordered(model[k]);
      native[k] = { sha256: hash(bytes), count: model[k].size ?? model[k].length };
    }
    state.push({ sha, saveCode: index.version, faces, native, model });
  }
}

if (state.length !== 2) throw Error('Both witness files are required');
state.sort((a, b) => a.sha.localeCompare(b.sha));
const meshCounts = [];
const distinctPoints = [];
const changedFaceSlots = [];
for (const grid of [0, 1e-9, 1e-6]) {
  for (const mode of ['stored', 'cyclic', 'unoriented']) {
    const [a, b] = state.map(x => triangles(x.faces, grid, mode));
    meshCounts.push({ grid, mode, left: a.length, right: b.length, common: overlap(a, b),
                      sameAtIndex: mode === 'stored' ? a.filter((v, i) => v === b[i]).length : null,
                      leftSHA256: hash(a.join(',')), rightSHA256: hash(b.join(',')) });
  }
  const [a, b] = state.map(x => points(x.faces, grid));
  distinctPoints.push({ grid, left: a.size, right: b.size, common: [...a].filter(p => b.has(p)).length });
}
const [l, r] = state.map(x => x.faces);
if (l.length === r.length) for (let i = 0; i < l.length; i++) {
  const a = triangles([l[i]], 0, 'unoriented'), b = triangles([r[i]], 0, 'unoriented');
  const n = overlap(a, b);
  if (n !== a.length || a.length !== b.length) changedFaceSlots.push([i, a.length, b.length, n]);
}
const files = state.map(({ sha, saveCode, faces, native }) => ({ sha, saveCode, displayFaces: faces.length, native }));
const sameBuiltGeometry = ordered(files[0].native) === ordered(files[1].native);
const [left, right] = state.map(x => x.model);
const fieldDifferences = {};
let maxVertexDifferenceMetres = 0;
function countDifference(a, b, at) {
  if (Object.is(a, b)) return;
  if (a instanceof Map && b instanceof Map) {
    for (const k of new Set([...a.keys(), ...b.keys()])) countDifference(a.get(k), b.get(k), at + '.*');
    return;
  }
  if (a && b && typeof a === 'object' && typeof b === 'object') {
    for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) {
      countDifference(a[k], b[k], at + '.' + (/^\d+$/.test(k) ? '*' : k));
    }
    return;
  }
  fieldDifferences[at] = (fieldDifferences[at] ?? 0) + 1;
  if (at === 'vertices.*.p.*') maxVertexDifferenceMetres = Math.max(maxVertexDifferenceMetres, Math.abs(a - b));
}
for (const k of ['vertices', 'edges', 'faces', 'bodies']) countDifference(left[k], right[k], k);
const result = { files, sameBuiltGeometry, fieldDifferences, maxVertexDifferenceMetres, meshCounts,
                 distinctPoints, changedFaceSlots,
                 note: 'Display face slots are local to stored order, not native face IDs.' };
fs.writeFileSync(dest, JSON.stringify(result, null, 2) + '\n');
console.log(JSON.stringify({ sameBuiltGeometry, changedFaceSlots }));
