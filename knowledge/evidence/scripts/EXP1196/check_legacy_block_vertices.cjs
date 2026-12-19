'use strict';

// Compare the candidate triple after the empty wide string with vertices in the same numeric configuration.
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const [root, maps, reader, proof] = process.argv.slice(2).map(v => path.resolve(v));
const P = require(path.join(reader, 'src/parasolid/partition'));
const XT = require(path.join(reader, 'src/parasolid/xt'));
const {build} = require(path.join(reader, 'src/brep/native'));
const {delta} = require('../EXP659/delta_with_forks.cjs');
const slots = [0, -4, -2, 2, 4];
const wanted = new Map();
for (const row of JSON.parse(fs.readFileSync(proof, 'utf8')).vertexRows) {
  if (row[5] < 2) continue;
  if (!wanted.has(row[0])) wanted.set(row[0], []);
  wanted.get(row[0]).push(row);
}
const counts = {};
const rows = [];
const count = (k, n=1) => {counts[k] = (counts[k] ?? 0) + n;};

function vertices(object) {
  try {return [...build(object).vertices].map(([id, node]) => [id, node.p]);}
  catch {return [];}
}

function states(source) {
  if (!source) return [];
  const blocks = P.sections(source, 0).out;
  const result = [];
  for (const [i, section] of blocks.entries()) {
    if (section.kind !== 'partition') continue;
    const bytes = Buffer.from(section.body);
    const parsed = XT.parse(bytes, true);
    if (parsed.error) continue;
    result.push([i, null, vertices(parsed)]);
    const history = blocks[i+1];
    if (history?.kind !== 'deltas') continue;
    const replayed = [];
    const r = delta(Buffer.from(history.body), {bytes, parsed}, XT, (g, live) => {
      replayed.push([i, g.id, vertices({...parsed, nodes: [...live.values()]})]);
    });
    if (r.error || Object.keys(r.mismatch ?? {}).length) count('unverifiedReplays');
    else result.push(...replayed);
  }
  return result;
}

function matches(nodes, q) {
  if (!q.every(Number.isFinite) || Math.hypot(...q) < 1e-12) return [];
  return nodes.filter(([, p]) => Math.hypot(p[0]-q[0], p[1]-q[1], p[2]-q[2]) <= 1e-9)
              .map(([id]) => id);
}

for (const file of fs.readdirSync(root, {recursive: true}).sort()) {
  if (!file.toLowerCase().endsWith('.sldprt')) continue;
  const raw = fs.readFileSync(path.join(root, file));
  const digest = createHash('sha256').update(raw).digest('hex');
  const short = digest.slice(0, 8);
  const group = wanted.get(short);
  if (!group) continue;
  const index = JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(maps, digest+'.json.gz'))));
  const streams = P.streams(raw);
  const resolved = Object.keys(streams).filter(k => /Config-\d+-ResolvedFeatures$/.test(k));
  const scopes = new Map();
  for (const [, id, code, at, x] of group) {
    const record = index.streams.find(s => s.id === id);
    const name = record?.name;
    const cfg = Number(name?.match(/Config-(\d+)-ResolvedFeatures$/)?.[1]);
    if (!Number.isInteger(cfg)) throw Error('checked ResolvedFeatures stream missing');
    if (!scopes.has(name)) {
      const full = name.replace(/-ResolvedFeatures$/, '-Partition');
      const b = streams[full] ?? streams[full.split('/').at(-1)];
      const legacy = cfg === 0 && resolved.length === 1 ?
        (streams[name.replace(/Config-0-ResolvedFeatures$/, 'Partition')] ?? streams.Partition) : null;
      scopes.set(name, states(b ?? legacy));
    }
    const pieces = [];
    for (const [start, end, kind, stream, offset] of index.spans) {
      if (stream !== id) continue;
      if (kind === 'deflate') pieces.push([0, zlib.inflateRawSync(raw.subarray(start, end))]);
      if (kind === 'stream' || kind === 'miniStream') pieces.push([offset, raw.subarray(start, end)]);
    }
    const b = Buffer.concat(pieces.sort((a, z) => a[0]-z[0]).map(x => x[1]));
    if (b.length !== record.n || !b.subarray(x+198, x+202).equals(Buffer.from('fffeff00', 'hex'))) {
      throw Error('indexed source does not contain the checked triplet');
    }
    const points = slots.map(j => [0, 8, 16].map(k => b.readDoubleLE(x+202+j+k)));
    const work = scopes.get(name);
    const found = [0, 0, 0, 0, 0];
    const details = [];
    let translated = 0;
    for (const [partition, replay, nodes] of work) {
      if (!nodes.length) continue;
      for (const [j, q] of points.entries()) {
        const hits = matches(nodes, q);
        found[j] += Number(hits.length > 0);
        if (j === 0 && hits.length) details.push([partition, replay, hits]);
      }
      translated += Number(matches(nodes, [points[0][0]+1e-6, ...points[0].slice(1)]).length > 0);
    }
    count('compared');
    count('readableNative', Number(work.some(q => q[2].length)));
    count('nativeMatches', Number(found[0] > 0));
    count('primaryMatches', Number(details.some(q => q[1] === null)));
    count('shiftedLookupMatches', Number(found.slice(1).some(n => n > 0)));
    count('shiftedPositionMatches', Number(translated > 0));
    rows.push([short, code, id, cfg, at, x+202, work.length, found, details, translated]);
  }
  wanted.delete(short);
  if (!wanted.size) break;
}
if (wanted.size) throw Error('fixture missing');
rows.sort((a, b) => a[0].localeCompare(b[0]) || a[2]-b[2] || a[4]-b[4]);
console.log(JSON.stringify({counts, rows}));
