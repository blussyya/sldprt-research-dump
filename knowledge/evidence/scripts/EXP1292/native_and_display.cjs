'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const zip = require('node:zlib');
const [reader, root, evidence, frozen] = process.argv.slice(2).map(x => path.resolve(x));
const {hash, library} = require(evidence + '/EXP1284/native_selection.cjs');
const {nativeQuad} = require(evidence + '/EXP1045/check_native_quad_tuples.cjs');
const R = library(reader, evidence);
const D = require(reader + '/src/display');
const O = require(reader + '/src/container/ole');
const M = require(reader + '/src/container/modern');

function countSaved(raw, archive) {
    let display = null;
    if (archive.ole) {
        const data = O.displayLists(raw, zip.inflateSync).bytes;
        if (data) display = D.extractDisplayLists(data, true);
    } else {
        const entries = archive.names.filter(n => /(?:^|\/)DisplayLists$/i.test(n));
        for (const n of entries) {
            const e = archive.by.get(n);
            if (e.size <= 100 || e.size > 128 * 1024 * 1024) continue;
            const comp = raw.subarray(e.dataStart, e.dataStart + e.compSize);
            let data;
            try { data = zip.inflateRawSync(comp, {maxOutputLength: e.size}); }
            catch { data = zip.inflateSync(comp, {maxOutputLength: e.size}); }
            assert.equal(data.length, e.size);
            assert.equal(M.crc32(data), e.crc);
            if (data.readUInt32LE(0) === 1 && data.readUInt32LE(4) === 1) {
                display = D.extractDisplayLists(data, false);
                break;
            }
        }
    }
    return (display?.faces ?? []).reduce((sum, f) => sum + f.triangleIndices.length / 3, 0);
}

function fixedPointKey(point) {
    const bytes = Buffer.alloc(24);
    // Native coordinates are binary64 metres. Ignore the sign of zero in the geometry key.
    point.forEach((v, j) => bytes.writeDoubleLE(v || 0, 8 * j));
    return bytes.toString('hex');
}

function quadKeys(mesh) {
    if (mesh.bodies.length !== 1 || mesh.bodies[0].type !== 'solid' || mesh.faces.length !== 6) return null;
    const loops = mesh.faces.map(face => nativeQuad(mesh, face)?.points.map(fixedPointKey));
    if (!loops.every(Boolean)) return null;
    const rotations = loop => loop.map((_, start) => [...loop.slice(start), ...loop.slice(0, start)].join(':'));
    const digest = labels => hash(Buffer.from(labels.join('\n')));
    return {nativeFaceLoopsOrdered: digest(loops.map(loop => loop.join(':'))),
        nativeFaceOrientedLoopSet: digest(loops.map(loop => rotations(loop).sort()[0]).sort()),
        nativeFaceUnorientedLoopSet: digest(loops.map(loop =>
            [...rotations(loop), ...rotations(loop.toReversed())].sort()[0]).sort())};
}

function sphereKeys(mesh) {
    if (mesh.bodies.length !== 1 || mesh.bodies[0].type !== 'solid' || mesh.faces.length !== 1) return null;
    const [face] = mesh.faces;
    const s = face.surface;
    if (s.type !== 'sphere' || face.loops.some(loop => loop.coedges.length)) return null;
    const key = x => hash(Buffer.from(JSON.stringify(x)));
    return {completeGeometry: key([fixedPointKey(s.c), fixedPointKey([s.r, 0, 0])]),
        chartFrame: key([fixedPointKey(s.a), fixedPointKey(s.x), s.sense, face.sameSense])};
}

const freeze = JSON.parse(fs.readFileSync(frozen));
const inputs = freeze.records.map(([scope, dir, source]) => {
    const raw = fs.readFileSync(path.join(root, scope, dir, 'model.SLDPRT'));
    assert.equal(hash(raw), source);
    const a = R.archive(raw);
    const selected = R.select(a, null);
    const head = R.sourceRows(a, selected, false).get(selected.selected);
    const built = head ? R.graphSections(head, 'native') : null;
    return [raw, a, {source, version: a.code, config: selected.selected,
        nativeFaces: built?.M.faces.length ?? null, quad: built ? quadKeys(built.M) : null,
        sphere: built ? sphereKeys(built.M) : null}];
});
// The native selections and keys above never consult the display.
console.log(JSON.stringify(inputs.map(([raw, a, row]) => ({...row, savedTriangles: countSaved(raw, a)})), null, 2));
