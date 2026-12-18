'use strict';

const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const {createHash} = require('node:crypto');

const [reader, index, ...roots] = process.argv.slice(2).map(p => path.resolve(p));
const {streams} = require(reader + '/src/parasolid/partition');
const {parseSLDPRT} = require(reader + '/src/display');
const codec = {inflateRaw: zlib.inflateRawSync, inflate: zlib.inflateSync};
const raw = JSON.parse(fs.readFileSync(index));
const compared = new Map();
for (const [set, report] of Object.entries(raw)) {
  for (const row of report.records) {
    const short = row.file.slice(0, 8);
    if (!compared.has(short)) compared.set(short, {set, f: short, savedCode: row.code, outcomes: new Set(), managers: 0, settingsItems: 0});
    const x = compared.get(short);
    x.managers++;
    if (row.state === 'checked') x.settingsItems += row.slots.filter(s => !s.inactive).length;
    x.outcomes.add(row.state);
  }
}
const holder = Buffer.from('moCThreadRefEntHolder_c');
const manager = Buffer.from('moCThreadRefMgr_c');
const ensure = new Set(compared.keys());
for (const root of roots) {
  for (const name of fs.readdirSync(root, {recursive: true}).sort()) {
    if (!/\.sldprt$/i.test(name)) continue;
    const b = fs.readFileSync(path.join(root, name));
    const h = createHash('sha256').update(b).digest('hex').slice(0, 8);
    if (!ensure.delete(h)) continue;
    const S = streams(b, codec);
    const D = parseSLDPRT(b, codec.inflateRaw, codec.inflate);
    const row = compared.get(h);
    row.outcomes = [...row.outcomes].sort();
    row.holders = Object.entries(S).filter(([k, v]) => /^Config-\d+$/.test(k.split('/').at(-1)) && Buffer.from(v).includes(manager) &&
      Buffer.from(v).includes(holder)).length;
    row.overlayCount = D.overlays?.length ?? 0;
    row.readableFaces = D.faces.length;
    row.rejectedRecords = D.rejected.length;
  }
}
if (ensure.size) throw Error('The input set is missing listed files');
const rows = [...compared.values()].sort((a, b) => a.f.localeCompare(b.f));
function group(which) {
 const summary = Object.create(null);
 for (const r of rows.filter(which)) {
   const k = [r.set, r.settingsItems > 0 ? 'active settings' : 'no active settings', r.holders > 0 ? 'has holder' : 'no holder',
            r.overlayCount > 0 ? 'has overlay' : r.readableFaces > 0 ? 'no overlay' : 'no saved faces'].join('/');
   summary[k] = (summary[k] ?? 0) + 1;
 }
 return summary;
}
console.log(JSON.stringify({summary: group(() => true), rows}, null, 1));
