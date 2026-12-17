'use strict';

// EXP-388. Check whether a repeated first packet is a repeated native body.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, reader, out] = process.argv.slice(2).map(x => path.resolve(x));
const partition = require(path.join(reader, 'src/parasolid/partition'));
const { parse } = require(path.join(reader, 'src/parasolid/xt'));
const { build } = require(path.join(reader, 'src/brep/native'));
const { extractDisplayLists } = require(path.join(reader, 'src/display'));
const hash = b => crypto.createHash('sha256').update(b).digest('hex');
const stringify = x => JSON.stringify(x, (_, v) => typeof v === 'bigint' ? String(v) : v);

function count(obj, key, n = 1) {
  obj[key] = (obj[key] ?? 0) + n;
}

const candidates = new Map();
const stats = {};
const files = new Set();
for (const folder of ['test files new', 'test files original', 'test files online']) {
  for (const rel of fs.readdirSync(path.join(root, folder), { recursive: true }).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const file = path.join(root, folder, rel);
    const raw = fs.readFileSync(file);
    const sha = hash(raw);
    if (files.has(sha)) continue;
    files.add(sha);
    const index = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps, sha + '.json.gz'))));
    const display = index.streams.find(s => s.type === 'DisplayLists' || s.type === 'DisplayLists__ZLB');
    if (!display) {
      count(stats, 'noDisplayStream');
      continue;
    }
    let main;
    try {
      main = partition.extractPrimary(raw);
    } catch {
      count(stats, 'noFirstPacket');
      continue;
    }
    const key = hash(main.inner);
    if (!candidates.has(key)) candidates.set(key, []);
    candidates.get(key).push({ sha, file, display, code: index.version });
    count(stats, 'comparedFirstPacket');
  }
}

const matched = [];
for (const [seedHash, group] of [...candidates].sort((a, b) => a[0].localeCompare(b[0]))) {
  if (group.length < 2) continue;
  const rows = [];
  count(stats, 'sharedPacketGroups');
  for (const { sha, file, display, code } of group.sort((a, b) => a.sha.localeCompare(b.sha))) {
    const raw = fs.readFileSync(file);
    const streams = partition.streams(raw);
    const main = partition.extractPrimary(raw, streams);
    const first = parse(main.inner, true);
    const seedFaces = first.nodes?.filter(n => n.type === 14).length ?? null;
    const whole = partition.readBody(raw);
    const model = build(whole.parsed);
    const modelHash = hash(stringify([Array.from(model.vertices), Array.from(model.edges),
                                      model.faces, model.bodies]));
    const bodyHash = hash(stringify(whole.parsed.nodes.map(n => [n.type, n.index, n.values])));
    const packed = Buffer.from(streams[display.name]);
    const expanded = display.type === 'DisplayLists__ZLB'
      ? Buffer.concat(display.parts[0].chunks.map(([a, z]) => zlib.inflateSync(packed.subarray(a + 8, z))))
      : packed;
    const shown = extractDisplayLists(expanded, display.type === 'DisplayLists__ZLB').faces;
    if (!shown.length) count(stats, 'repeatedPacketButNoDisplayFaces');
    const saved = crypto.createHash('sha256');
    let triangles = 0;
    for (const f of shown) {
      const values = Buffer.allocUnsafe(f.triangleIndices.length * 12);
      for (let i = 0; i < f.triangleIndices.length; i++) {
        for (let j = 0; j < 3; j++) values.writeFloatLE(f.vertices[f.triangleIndices[i] * 3 + j], i * 12 + j * 4);
      }
      saved.update(values);
      triangles += f.triangleIndices.length / 3;
    }
    const active = model.faces.map(x => x.displayId).sort((a, b) => a - b);
    const mesh = shown.map(f => f.metadata?.rawId).filter(Number.isSafeInteger).sort((a, b) => a - b);
    const sameIdMultiset = active.length === shown.length && stringify(active) === stringify(mesh);
    count(stats, 'repeatedFiles');
    count(stats, 'repeatedFirstPacketWithZeroFaces', Number(seedFaces === 0));
    count(stats, 'sameNativeAndDisplayFaceCount', Number(active.length === shown.length));
    count(stats, 'sameNativeAndDisplayFaceIds', Number(sameIdMultiset));
    count(stats, 'assembledUsedLocalBodies', Number(whole.kind === 'partition + local'));
    rows.push({ sha, saveCode: code, firstBytes: main.inner.length, seedFaces,
                assembledFaces: active.length, displayFaces: shown.length, triangles, sameIdMultiset,
                nativeBodySHA256: bodyHash, builtGeometrySHA256: modelHash,
                savedTrianglesSHA256: saved.digest('hex') });
  }
  count(stats, 'groupsDistinctAssembledNativeBodies', Number(new Set(rows.map(r => r.nativeBodySHA256)).size === rows.length));
  count(stats, 'groupsDifferentSavedTriangles', Number(new Set(rows.map(r => r.savedTrianglesSHA256)).size > 1));
  matched.push([seedHash, rows]);
}
const data = Buffer.from(JSON.stringify(matched));
fs.writeFileSync(out, zlib.gzipSync(data));
console.log(JSON.stringify({ totals: stats, rangesSHA256: hash(data) }, null, 2));
