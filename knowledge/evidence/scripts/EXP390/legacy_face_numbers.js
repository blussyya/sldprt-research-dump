'use strict';

// EXP-390. Check footer numbers against owners from native edge loops.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, ranges, out] = process.argv.slice(2).map(x => path.resolve(x));
const P = require(path.join(reader, 'src/parasolid/partition'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { extractDisplayLists } = require(path.join(reader, 'src/display'));
const hash = b => crypto.createHash('sha256').update(b).digest('hex');
const rawRanges = JSON.parse(zlib.gunzipSync(fs.readFileSync(ranges)));
const ref = new Map(rawRanges.map(([d,i,j,code,z,n,fields]) => [[d,i,j,z].join(':'), fields]));
const wanted = new Set(rawRanges.map(x => x[0]));
const seen = new Set();
const byCode = {};
const rows = [];

function inc(c, k, n = 1) {
  c[k] = (c[k] ?? 0) + n;
}

function word(b, p) {
  return b.readUInt32LE(p);
}

function suffix(b, p, q, code, next) {
  if (q - p < 18 || word(b, p) !== 0 || word(b, p + 4) !== 1 || word(b, p + 8) !== 0xffffffff) {
    return null;
  }
  if (code === 4400 || code === 4700) return [p + 14, 'earlierWord'];
  if (code === 6000 && q - p >= 30 && word(b, p + 18) === 21 && word(b, p + 22) === 0) {
    return [p + 26, 'code6000'];
  }
  if (code === 7000) {
    if (q - p >= 38 && word(b, p + 22) === 1 && word(b, p + 26) === 0xffffffff &&
        word(b, p + 30) === 2) return [p + 34, 'longTail'];
    if (next && q - p >= 38 && word(b, q - 16) === 1 && word(b, q - 12) === 0xffffffff &&
        word(b, q - 8) === 2) return [q - 4, 'appearanceThenTail'];
    if (q - p >= 30 && b.readUInt16LE(p + 12) === 0 && word(b, p + 22) === 0) {
      return [p + 26, 'shortTail'];
    }
  }
  return [null, 'leadingWordsOnly'];
}

for (const folder of ['test files new', 'test files original', 'test files online']) {
  for (const rel of fs.readdirSync(path.join(root, folder), { recursive: true }).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const b = fs.readFileSync(path.join(root, folder, rel)), sha = hash(b);
    if (!wanted.has(sha) || seen.has(sha)) continue;
    seen.add(sha);
    const map = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps, sha + '.json.gz'))));
    const all = P.streams(b), ds = map.streams.find(s => s.type === 'DisplayLists__ZLB');
    const code = map.version, c = byCode[code] ?? (byCode[code] = {});
    const model = build(P.readBody(b).parsed);
    const edgeFaces = new Map(), nativeIds = new Set(), edgesByFace = new Map();
    for (const f of model.faces) {
      nativeIds.add(f.displayId);
      const edges = new Set(f.loops.flatMap(l => l.coedges.map(ce => model.edges.get(ce.edge).displayId)));
      edgesByFace.set(f, edges);
      for (const id of edges) {
        if (!edgeFaces.has(id)) edgeFaces.set(id, new Set());
        edgeFaces.get(id).add(f);
      }
    }
    for (const [j, section] of ds.parts.entries()) {
      const data = Buffer.concat(section.chunks.map(([p, q]) => zlib.inflateSync(all[ds.name].subarray(p + 8, q))));
      const faces = extractDisplayLists(data, true).faces;
      for (let k = 0; k < faces.length; k++) {
        const f = faces[k], next = faces[k + 1];
        const q = next ? next.offset - 10 : data.length;
        const key = [sha, ds.id, j, f.geometryEnd].join(':');
        const array = ref.get(key);
        if (!array) continue;
        ref.delete(key);
        const p = array[4];
        inc(c, 'faces');
        const record = suffix(data, p, q, code, next);
        if (!record) continue;
        const [at, variant] = record;
        inc(c, 'leadingWords');
        inc(c, variant);
        if (at === null) {
          rows.push([sha, ds.id, j, code, p, null, variant]);
          continue;
        }
        const candidate = word(data, at);
        const labels = [...new Set(f.edgeAnnotations.map(e => e.id).filter(Boolean))];
        const known = labels.filter(id => edgeFaces.has(id));
        let native = null;
        let complete = false;
        if (known.length >= 2) {
          let common = new Set(edgeFaces.get(known[0]));
          for (const id of known.slice(1)) common = new Set([...common].filter(x => edgeFaces.get(id).has(x)));
          if (common.size === 1) {
            const [face] = common;
            native = face.displayId;
            complete = labels.length === known.length && labels.length === edgesByFace.get(face).size;
            inc(c, 'uniqueOwner');
            inc(c, 'matchingId', Number(candidate === native));
            inc(c, 'candidateIsNativeId', Number(nativeIds.has(candidate)));
            inc(c, 'completeBoundary', Number(complete));
            inc(c, 'completeBoundaryMatches', Number(complete && candidate === native));
            for (const shift of [-2, 2]) if (at + shift >= p && at + shift + 4 <= q) {
              inc(c, 'shiftedCompared' + shift);
              inc(c, 'shiftedMatches' + shift, Number(word(data, at + shift) === native));
            }
          } else inc(c, 'ambiguousOwner');
        } else inc(c, 'tooFewKnownEdges');
        rows.push([sha, ds.id, j, code, p, at, variant, candidate, native, complete]);
      }
    }
  }
}
if (ref.size) throw Error('Missing bounded display faces: ' + ref.size);
rows.sort((a, b) => a[0].localeCompare(b[0]) || a[1] - b[1] || a[2] - b[2] || a[4] - b[4]);
const data = Buffer.from(JSON.stringify(rows));
fs.writeFileSync(out, zlib.gzipSync(data));
console.log(JSON.stringify({ byCode, rangesSHA256: hash(data) }, null, 2));
