'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const assert = require('node:assert/strict');

const [reader, ...roots] = process.argv.slice(2).map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const H = require(reader + '/src/container/history');
const {build} = require(reader + '/src/brep/native');
const {parseSLDPRT} = require(reader + '/src/display');
const {dist, sub, dot, cross} = require(reader + '/src/geom/eval');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const stamp = b => createHash('sha256').update(b).digest('hex');
const equal = (a, b) => a.join(',') === b.join(',');

function triangle(f, m) {
  if (f.surface.type !== 'plane' || f.loops.length !== 1 || f.loops[0].coedges.length !== 3) return null;
  const edges = f.loops[0].coedges.map(c => {
    const e = m.edges.get(c.edge);
    if (!e || e.curve.type !== 'line' || !e.v?.every(v => m.vertices.has(v))) return null;
    return c.sense ? e.v : [e.v[1], e.v[0]];
  });
  if (!edges.every(Boolean) || edges.some((e, i) => e[1] !== edges[(i + 1) % 3][0])) return null;
  const ids = edges.map(e => e[0]);
  if (new Set(ids).size !== 3) return null;
  const points = ids.map(id => m.vertices.get(id).p);
  const n = f.sameSense ? f.surface.n : f.surface.n.map(u => -u);
  if (dot(cross(sub(points[1], points[0]), sub(points[2], points[0])), n) <= 1e-18) return null;
  return {face: f.id, points};
}

function walk(m, parsed) {
  const S = m.bodies[0].regions.filter(r => r.type === 'solid').flatMap(r => r.shells).filter(s => s.faces.length);
  if (S.length !== 1) return [];
  const N = new Map(parsed.nodes.map(n => [n.index, n]));
  const seen = new Set(), sequence = [];
  let at = N.get(S[0].index)?.values.face;
  while (at) {
    const node = N.get(at);
    assert(node?.type === 14 && !seen.has(at));
    seen.add(at);
    sequence.push(node.values.node_id);
    at = node.values.next;
  }
  return sequence;
}

function match(file, h) {
  const all = P.streams(file, codec);
  const hist = H.saved(Object.keys(all), k => all[k]);
  const code = hist.version ?? hist.history.at(-1)?.version ?? 0;
  const native = Object.fromEntries(Object.entries(all).filter(([k]) =>
    !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const pick = P.extractPrimary(file, native, codec);
  const parsed = P.assemble(native, pick.name, codec, {}).parsed;
  const m = build(parsed);
  if (m.bodies.length !== 1 || !m.faces.length) return null;
  const triangles = m.faces.map(f => triangle(f, m));
  if (!triangles.every(Boolean)) return null;

  const shellOrder = walk(m, parsed);
  const allFaces = new Set(triangles.map(f => f.face));
  const descendingIds = [...allFaces].sort((a, b) => b - a);
  const saved = parseSLDPRT(file, codec.inflateRaw, codec.inflate).faces;
  const rows = [];
  let unmatched = 0;
  for (const sf of saved) {
    if (sf.triangleIndices.length !== 3) {
      unmatched++;
      continue;
    }
    const ps = Array.from(sf.triangleIndices, i => Array.from(sf.vertices.slice(i * 3, i * 3 + 3)));
    const choices = triangles.map(t => {
      const match = ps.map(p => t.points.flatMap((q, i) => dist(p, q) <= 20e-9 ? [i] : []));
      return {t, ids: match.map(x => x[0]), unique: match.every(x => x.length === 1)};
    }).filter(x => x.unique && new Set(x.ids).size === 3);
    if (choices.length !== 1) {
      unmatched++;
      continue;
    }
    const {t, ids} = choices[0];
    const error = Math.max(...ps.map((p, i) => dist(p, t.points[ids[i]])));
    const bits = ps.every((p, i) => p.every((u, j) => Object.is(u, Math.fround(t.points[ids[i]][j]))));
    rows.push({face: t.face, bits, error, tuple: ids, tupleMatch: equal(ids, [1, 2, 0])});
  }
  const order = rows.map(r => r.face);
  const full = !unmatched && order.length === allFaces.size && new Set(order).size === order.length;
  return {file: h, code, nativeFaces: m.faces.length, matched: rows.length, unmatched,
          complete: full, shellOrderExact: full && equal(shellOrder, order),
          descendingIdsExact: full && equal(descendingIds, order),
          enumerationExact: full && equal([...allFaces], order),
          shellOrder, observed: rows};
}

const seen = new Set(), rows = [];
let readErrors = 0;
for (const root of roots) {
  for (const n of fs.readdirSync(root, {recursive: true}).sort()) {
    if (!/\.sldprt$/i.test(n) || n.split(path.sep).includes('not-a-part')) continue;
    const file = fs.readFileSync(path.join(root, n)), h = stamp(file);
    if (seen.has(h)) continue;
    seen.add(h);
    try {
      const result = match(file, h);
      if (result) rows.push(result);
    } catch (e) {
      readErrors++;
    }
  }
}
console.log(JSON.stringify({files:seen.size,readErrors,rows:rows.sort((a,b)=>a.file.localeCompare(b.file))}));
