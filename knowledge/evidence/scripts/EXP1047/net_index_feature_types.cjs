'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');
const [reader, root, selections] = process.argv.slice(2).map(p => path.resolve(p));
const P = require(reader + '/src/parasolid/partition');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const selected = new Set(fs.readFileSync(selections, 'utf8').trim().split('\n').map(l => JSON.parse(l)[0]));
for (const name of fs.readdirSync(root, {recursive: true}).sort()) {
  if (!/\.sldprt$/i.test(name)) continue;
  const b = fs.readFileSync(path.join(root, name));
  const h = createHash('sha256').update(b).digest('hex');
  if (!selected.delete(h)) continue;
  const streams = P.streams(b, codec);
  for (const [k, bytes] of Object.entries(streams)) {
    if (!/^KeyWords(?:__ZLB)?$/i.test(k.split('/').at(-1))) continue;
    let data = Buffer.from(bytes);
    if (k.endsWith('__ZLB')) {
      const q = P.sections(bytes, 0, codec);
      if (q.error) {
        console.log(JSON.stringify([h, 'cannotRead']));
        continue;
      }
      data = Buffer.concat(q.out.map(x => Buffer.from(x.body)));
    }
    const text = data.toString('utf8');
    const rows = [];
    for (const m of text.matchAll(/<([A-Za-z]+)\s+(?:[^<>"]|"[^"]*")*>/g)) {
      const id = /\bid="(\d+)"/.exec(m[0]);
      if (!id) continue;
      const type = /\bType="([^"]*)"/.exec(m[0])?.[1] ?? '';
      rows.push([Number(id[1]), m[1], type]);
    }
    console.log(JSON.stringify([h, rows]));
  }
}
