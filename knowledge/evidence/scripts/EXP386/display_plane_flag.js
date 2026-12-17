'use strict';

// EXP-386. Compare the late prefix word with the downstream surface record.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const [root, maps, repo, out] = process.argv.slice(2).map(x => path.resolve(x));
const part = require(path.join(repo, 'src/parasolid/partition'));
const display = require(path.join(repo, 'src/display'));

const byCode = {};
const totals = {};
const rows = [];
const seen = new Set();

function count(c, k, n = 1) {
  c[k] = (c[k] ?? 0) + n;
}

for (const folder of ['test files new', 'test files original', 'test files online']) {
  for (const rel of fs.readdirSync(path.join(root, folder), { recursive: true }).sort()) {
    if (!/\.sldprt$/i.test(rel) || rel.split(path.sep).includes('not-a-part')) continue;
    const file = fs.readFileSync(path.join(root, folder, rel));
    const sha = crypto.createHash('sha256').update(file).digest('hex');
    if (seen.has(sha)) continue;
    seen.add(sha);
    const index = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps, sha + '.json.gz'))));
    const stream = index.streams.find(s => s.type === 'DisplayLists');
    if (!stream) continue;
    const b = Buffer.from(part.streams(file)[stream.name]);
    const faces = display.extractDisplayLists(b, false).faces;
    const c = byCode[index.version] ?? (byCode[index.version] = {});
    for (let j = 0; j < faces.length; j++) {
      const f = faces[j];
      const p = f.offset;
      if (p < 40 || b.readUInt16LE(p - 10) !== 0) continue;
      count(c, 'longPrefixes');
      const lengthCount = b.readUInt32LE(p - 36);
      const triangleCount = b.readUInt32LE(p - 40);
      if (lengthCount !== f.stripLengths.length || triangleCount !== f.triangleIndices.length / 3) {
        count(c, 'countMismatch');
        continue;
      }
      const meta = f.metadata;
      if (!meta) {
        count(c, 'noSurfaceTag');
        continue;
      }
      const a = p - 32;
      const words = Array.from({ length: 8 }, (_, i) => b.readUInt32LE(a + 4 * i));
      count(c, 'surfaceTags');
      const w = words[3];
      const plane = meta.typeTag === 4001;
      count(c, 'planeTags', Number(plane));
      count(c, 'prefixConstantWords', Number(words[0] === 1 && words.slice(1).every((x, i) => i === 2 || x === 0)));
      for (let bit = 0; bit < 32; bit++) {
        count(c, 'bit' + bit + 'PredictsPlane', Number(Boolean(w & (1 << bit)) === plane));
      }
      count(c, 'bit21InLayout' + meta.layout, Number(Boolean(w & (1 << 21))));
      count(c, 'layout' + meta.layout);
      if (j + 1 < faces.length && faces[j + 1].metadata) {
        count(c, 'nextSurfaceTagCompared');
        count(c, 'nextSurfaceTagAgrees', Number(Boolean(w & 256) === (faces[j + 1].metadata.typeTag === 4001)));
      }
      rows.push([sha, stream.id, index.version, a, p, meta.typeTag, meta.layout, w]);
    }
  }
}
for (const c of Object.values(byCode)) {
  for (const [k, v] of Object.entries(c)) count(totals, k, v);
}
rows.sort((x, y) => x[0].localeCompare(y[0]) || x[1] - y[1] || x[3] - y[3]);
const data = Buffer.from(JSON.stringify(rows));
fs.writeFileSync(out, zlib.gzipSync(data));
const rangesSHA256 = crypto.createHash('sha256').update(data).digest('hex');
console.log(JSON.stringify({ totals, byCode, rangesSHA256 }, null, 2));
