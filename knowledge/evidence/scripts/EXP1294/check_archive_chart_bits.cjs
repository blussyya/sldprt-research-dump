'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const [reader, fixtures, evidence, frozen] = process.argv.slice(2);
const {hash, library} = require(path.resolve(evidence, 'EXP1284/native_selection.cjs'));
const {archive, select, sourceRows} = library(reader, evidence);
const list = JSON.parse(fs.readFileSync(frozen));
const sphereBits = list.map(row => {
    const raw = fs.readFileSync(path.join(fixtures, 'test files new', row.release, 'C14_sphere', 'model.SLDPRT'));
    assert.equal(hash(raw), row.sha);
    const A = archive(raw), sel = select(A, null);
    const head = sourceRows(A, sel, false).get(sel.selected);
    const nodes = head.primary[0].parsed.nodes;
    const faces = nodes.filter(n => n.name === 'FACE');
    assert.equal(faces.length, 1);
    const [f] = faces;
    const s = nodes.find(n => n.index === f.values.surface);
    assert.equal(s.name, 'SPHERE');
    const fields = {};
    for (const key of ['centre','axis','x_axis','radius']) {
        const values = typeof s.values[key] === 'number' ? [s.values[key]] : Array.from(s.values[key]);
        // Compare decoded binary64 bits, including the sign of zero. No vector normalization.
        const bytes = Buffer.alloc(values.length * 8);
        values.forEach((v,i) => bytes.writeDoubleLE(v, 8*i));
        fields[key] = hash(bytes);
    }
    return {file: row.sha, fields, surfaceSense: s.values.sense, faceSense: f.values.sense};
});
const [left,right] = sphereBits;
const exact = Object.fromEntries(Object.entries(left.fields).map(([name,h]) => [name,h === right.fields[name]]));
console.log(JSON.stringify({sourceSha:hash(fs.readFileSync(frozen)), sphereBits, exact,
    exactSurfaceSense: left.surfaceSense === right.surfaceSense, exactFaceSense: left.faceSense === right.faceSense}, null, 2));
