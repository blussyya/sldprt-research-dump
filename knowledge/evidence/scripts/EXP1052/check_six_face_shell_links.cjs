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
const {parseSLDPRT} = require(reader + '/src/display');
const {dist} = require(reader + '/src/geom/eval');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const order = [2, 3, 1, 1, 3, 0];
const same = (a, b) => a.join(',') === b.join(',');
const geometryBound = 20e-9;
function predictedSequence(f, source) {
  return [...f.slice(0, -2), ...f.slice(-2).reverse()].map(q =>
    order.map(i => source ? q.points[i] : q.points[i].map(Math.fround)));
}
function nativeShellOrder(model, parsed) {
  const N=new Map(parsed.nodes.map(x=>[x.index,x]));
  const order=[],shells=[];
  for(const body of model.bodies)
   for(const region of body.regions.filter(r=>r.type==='solid'))
    for(const shell of region.shells){
     const q=N.get(shell.index);
     if(!q||!q.values.face)continue;
     const walk=[];const seen=new Set();let at=q.values.face;
     while(at&&!seen.has(at)){
      const F=N.get(at);if(!F||F.type!==14)break;
      seen.add(at);
      walk.push(F.values.node_id);
      at=F.values.next;
     }
     order.push(...walk);shells.push([shell.index,q.values.face,walk]);
    }
  return {order,shells};
}
function observe(native, display) {
  const rows = [];
  for (const face of display) {
    if (face.triangleIndices.length !== 6) continue;
    const p = Array.from(face.triangleIndices).map(i => Array.from(face.vertices.slice(i * 3, i * 3 + 3)));
    const options = native.map(q => {
      const candidate = p.map(x => {
        const nearest = q.points.map((y, i) => [dist(x, y), i]).sort((a, b) => a[0] - b[0]);
        return nearest[0][0] < nearest[1][0] ? nearest[0] : [Infinity, -1];
      });
      return {q, indices: candidate.map(c => c[1]), distances: candidate.map(c => c[0])};
    }).filter(x => new Set(x.indices).size === 4 && x.indices.every(k => k >= 0));
    const inside = options.filter(x => Math.max(...x.distances) <= geometryBound);
    if (inside.length !== 1) continue;
    const [x] = inside;
    const exactBits = p.every((u, j) => u.every((v, k) =>
      Object.is(v, Math.fround(x.q.points[x.indices[j]][k]))));
    rows.push({face: x.q.f.id, indices: x.indices, exactBits,
               errorMetres: Math.max(...x.distances)});
  }
  return rows;
}
function identify(file, h) {
  const named = P.streams(file, codec);
  const hist = H.saved(Object.keys(named), k => named[k]);
  const saveCode = hist.version ?? hist.history.at(-1)?.version ?? 0;
  const source = Object.fromEntries(Object.entries(named).filter(([k]) =>
    !/(?:DisplayLists|LWDATA|Preview|VisualStates|DLUpdateStamp)/i.test(k)));
  const cfg = P.extractPrimary(file, source, codec);
  const selected = P.assemble(source, cfg.name, codec, {});
  const body = build(selected.parsed);
  if (body.bodies.length !== 1 || body.faces.length !== 6) return null;
  const quads = body.faces.map(f => nativeQuad(body, f));
  if (!quads.every(Boolean)) return null;
  const predicted = predictedSequence(quads, false);
  const d = parseSLDPRT(file, codec.inflateRaw, codec.inflate);
  const seen = observe(quads, d.faces);
  const saved = seen.map(x => x.face);
  const ids = body.faces.map(f => f.id);
  const link = nativeShellOrder(body,selected.parsed);
  const expected = [...ids.slice(0, -2), ...ids.slice(-2).reverse()];
  const complete = seen.length === 6 && d.faces.length === 6 && new Set(saved).size === 6;
  const allTupleOrder = complete && seen.every(x => same(x.indices, order));
  const roundedExact = complete && seen.every(x => x.exactBits);
  let allOrderedPositionBits = null;
  if (complete) {
    const actual = d.faces.map(f => Array.from(f.triangleIndices).map(i =>
      Array.from(f.vertices.slice(3 * i, 3 * i + 3))));
    allOrderedPositionBits = actual.every((a, i) => a.every((u, j) =>
      u.every((v, k) => Object.is(v, predicted[i][j][k]))));
  }
  return {file: h, saveCode, native: ids, expected, saved, observed: seen, complete,
          savedFaces: d.faces.length, allTupleOrder, roundedExact, allOrderedPositionBits,link,
          linkMatches:complete&&same(link.order,saved),
          orderMatches: complete && same(expected, saved),
          enumerationMatches: complete && same(ids, saved),
          descendingIdMatches: complete && same([...ids].sort((a,b)=>b-a), saved),
          reverseEnumerationMatches: complete && same([...ids].reverse(), saved)};
}
const hashes = new Set();
const rows = [];
let nativeReadErrors = 0;
for (const root of roots) {
  for (const n of fs.readdirSync(root, {recursive: true}).sort()) {
    if (!/\.sldprt$/i.test(n) || n.split(path.sep).includes('not-a-part')) continue;
    const b = fs.readFileSync(path.join(root, n));
    const h = createHash('sha256').update(b).digest('hex');
    if (hashes.has(h)) continue;
    hashes.add(h);
    try {
      const result = identify(b, h);
      if (result) rows.push(result);
    } catch (e) {
      nativeReadErrors++;
    }
  }
}
console.log(JSON.stringify({files: hashes.size, nativeReadErrors, rows: rows.sort((a,b)=>a.file.localeCompare(b.file))}));
