'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');

const [reader, root] = process.argv.slice(2).map(p => path.resolve(p));
const {streams} = require(reader + '/src/parasolid/partition');
const {saved} = require(reader + '/src/container/history');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const literal = name => Buffer.concat([Buffer.from([255, 255, 1, 0, name.length, 0]), Buffer.from(name)]);
const manager = literal('moCThreadRefMgr_c');
const explosion = literal('moPrtExplViewManager_c');
const seen = new Set();
for (const name of fs.readdirSync(root, {recursive: true}).sort()) {
  if (!/\.sldprt$/i.test(name)) continue;
  const raw = fs.readFileSync(path.join(root, name));
  const hash = createHash('sha256').update(raw).digest('hex');
  if (seen.has(hash)) continue;
  seen.add(hash);
  const contents = streams(raw, codec);
  const history = saved(Object.keys(contents), key => contents[key]);
  const code = history.version ?? history.history.at(-1)?.version ?? 0;
  for (const [key, bytes] of Object.entries(contents)) {
    const id = /^Config-(\d+)$/.exec(key.split('/').at(-1));
    if (!id) continue;
    const b = Buffer.from(bytes);
    const a = b.indexOf(manager);
    if (a < 0 || a + manager.length + 2 > b.length) continue;
    const p = a + manager.length;
    const q = b.indexOf(explosion, p);
    if (q < 0 || q - p > 65536) {
      console.log(JSON.stringify([hash, code, Number(id[1]), a, q, null]));
      continue;
    }
    console.log(JSON.stringify([hash, code, Number(id[1]), a, q, b.subarray(p, q).toString('base64')]));
  }
}
