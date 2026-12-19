'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const Z = require('node:zlib');
const {createHash} = require('node:crypto');
const [reader, ...files] = process.argv.slice(2);
const P = require(path.resolve(reader, 'src/parasolid/partition'));
const XT = require(path.resolve(reader, 'src/parasolid/xt'));
const N = require(path.resolve(reader, 'src/brep/native'));
const G = require(path.resolve(reader, 'src/geom/eval'));
const OLE = require(path.resolve(reader, 'src/container/ole'));
const MODERN = require(path.resolve(reader, 'src/container/modern'));
const PI = Math.PI;
const TAU = 2 * PI;
const EPS = 1e-12;
const mod = (a, n) => (a % n + n) % n;

function openPartition(bytes) {
    const type = /^(?:Contents\/)?(?:Config-\d+-)?Partition$/i;
    if (MODERN.isOLE2(bytes)) {
        const ole = OLE.read(bytes);
        const choices = ole.entries.filter(e=>type.test(e.name));
        assert.equal(choices.length,1);
        return [choices[0].name,Buffer.from(ole.stream(choices[0]))];
    }
    const dir = MODERN.readDirectory(bytes);
    assert(dir);
    const choices = dir.filter(e=>type.test(e.name));
    assert.equal(choices.length,1);
    const e = choices[0];
    assert(e.size <= 128*1024*1024);
    const p = Z.inflateRawSync(bytes.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:e.size});
    assert.equal(p.length,e.size);
    assert.equal(MODERN.crc32(p),e.crc);
    return [e.name,p];
}

function native(bytes) {
    const [partition, bin] = openPartition(bytes);
    const read = P.sections(bin,0);
    const bodies = read.out.filter(s => s.kind === 'partition');
    assert.equal(bodies.length, 1);
    const parsed = XT.parse(Buffer.from(bodies[0].body), true);
    assert(!parsed.error);
    return {m:N.build(parsed), schema:parsed.header.schema, partition};
}

function ringEdges(m, f) {
    return f.loops.flatMap(l => l.coedges.map(c => m.edges.get(c.edge)));
}

function projectionExtrema(x, y, start, span) {
    const phase = Math.atan2(y, x);
    const rays = [start, start + span];
    for (const a of [phase, phase + PI]) {
        const offset = mod(a - start, TAU);
        if (offset <= span) rays.push(start + offset);
    }
    const values = rays.map(a => x * Math.cos(a) + y * Math.sin(a));
    return [Math.min(...values), Math.max(...values)];
}

function classify(m) {
    const curved = m.faces.filter(f => f.surface.type !== 'plane');
    assert.equal(curved.length, 1);
    const [f] = curved;
    const s = f.surface;
    const out = {family:s.type, id:f.id, displayId:f.displayId, dimensions:[], rays:[]};
    assert(m.faces.every(other => other.body === f.body));
    if (s.type === 'cone') {
        assert.equal(m.faces.length, 2);
        const E = ringEdges(m, f);
        assert(E.length === 1 && E[0].curve.type === 'circle' && !E[0].v && m.vertices.size === 1);
        const ring = E[0].curve;
        const tip = [...m.vertices.values()][0].p;
        const v = G.sub(tip, ring.c);
        const along = G.dot(v, ring.n);
        assert(G.norm(G.cross(v, ring.n)) <= EPS);
        assert(Math.abs(Math.abs(G.dot(s.a, ring.n)) - 1) <= EPS);
        out.bounds = ring.n.map((a,k) => {
            const radius = ring.r * Math.sqrt(Math.max(0, 1 - a ** 2));
            return [ring.c[k] + Math.min(-radius, v[k]), ring.c[k] + Math.max(radius, v[k])];
        });
        out.rays = [[ring.r, TAU]];
        out.height = Math.abs(along);
    } else if (s.type === 'sphere') {
        assert(!ringEdges(m, f).length && m.faces.length === 1);
        out.bounds = s.c.map(v => [v-s.r,v+s.r]);
        out.rays = [[s.r, TAU], [s.r, PI]];
    } else if (s.type === 'torus') {
        const edges = ringEdges(m, f);
        const Y = G.cross(s.a, s.x);
        let start = 0, span = TAU;
        if (edges.length) {
            assert.equal(edges.length, 2);
            assert.equal(m.faces.length, 3);
            const poles = edges.map(e => {
                assert(e.curve.type === 'circle' && !e.v && Math.abs(e.curve.r - s.r) <= EPS);
                const cap = m.faces.find(p => p !== f && p.surface.type === 'plane' && ringEdges(m, p).some(q => q.id === e.id));
                assert(cap);
                const ray = G.mul(G.sub(e.curve.c, s.c), 1/s.R);
                assert(Math.abs(G.norm(ray) - 1) <= EPS);
                const tangent = G.cross(s.a, ray);
                const direction = G.dot(G.mul(cap.surface.n, cap.sameSense ? 1 : -1), tangent);
                assert(Math.abs(Math.abs(direction) - 1) <= EPS);
                return {angle:Math.atan2(G.dot(ray, Y), G.dot(ray, s.x)), direction};
            });
            start = poles.find(q => q.direction < 0).angle;
            span = mod(poles.find(q => q.direction > 0).angle - start, TAU);
            assert(Math.abs(span - PI/2) <= EPS);
            out.family = 'quarter-torus';
        } else {
            assert.equal(m.faces.length, 1);
        }
        assert(s.R > s.r);
        // Project the tube support onto each world axis. It is monotone in the radial projection since R > r.
        out.bounds = s.a.map((a,k) => {
            const [r0,r1] = projectionExtrema(s.x[k], Y[k], start, span);
            return [s.c[k]+s.R*r0-s.r*Math.hypot(r0,a), s.c[k]+s.R*r1+s.r*Math.hypot(r1,a)];
        });
        out.startRadians = start;
        out.rays = [[s.R+s.r, span], [s.r, TAU]];
    } else {
        assert.fail('unsupported curved support');
    }
    out.dimensions = out.bounds.map(([a,b])=>b-a);
    out.diagonal = Math.hypot(...out.dimensions);
    assert(out.diagonal > 0 && out.rays.every(([radius, span]) => radius > 0 && span > 0));
    return out;
}

function prediction(q, diag, rays, scale = rays.length, formula = 'modern') {
    const tolerance = formula === 'modern' ? 0.05 * diag / (6 + 1.6 * q) : 0.025 * diag / q;
    return rays.map(([r, span]) => {
        const theta = Math.acos(Math.max(-1, 1 - tolerance / (scale * r)));
        return Math.max(1, Math.ceil(span / (2 * theta)));
    });
}

module.exports = {native, classify, prediction};

if (require.main === module) {
    const rows = files.map(file => {
        const bytes = fs.readFileSync(file);
        const {m, schema, partition} = native(bytes);
        const c = classify(m);
        const fixed = prediction(46, c.diagonal, c.rays);
        const runs = {q45:prediction(45, c.diagonal, c.rays),
            q47:prediction(47, c.diagonal, c.rays),
            old40:prediction(40, c.diagonal, c.rays, c.rays.length, 'old'),
            noSplit46:prediction(46, c.diagonal, c.rays, 1),
            splitAll46:prediction(46, c.diagonal, c.rays, 2)};
        const presets = Object.fromEntries(Array.from({length:105},(_,i) =>
            [i+1,prediction(i+1,c.diagonal,c.rays)]));
        return {sha:createHash('sha256').update(bytes).digest('hex'), family:c.family,
            face:c.displayId, schema, partition, diagonalMetres:c.diagonal,
            dimensionsMetres:c.dimensions, raysMetresRadians:c.rays, fixed, runs, presets};
    }).sort((a,b) => a.sha.localeCompare(b.sha));
    console.log(JSON.stringify({rows}, null, 2));
}
