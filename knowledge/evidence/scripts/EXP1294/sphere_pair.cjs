'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const z = require('node:zlib');
const [reader0, fixtures, evidence, mode, snapshot] = process.argv.slice(2);
const reader = path.resolve(reader0);
const readModule = n => require(reader + '/src/' + n);
const {hash, library} = require(path.resolve(evidence, 'EXP1284/native_selection.cjs'));
const O = readModule('container/ole'), M = readModule('container/modern');
const D = readModule('display'), G = readModule('geom/eval');
const R = library(reader, evidence);
const TAU = 2 * Math.PI, TOL = 1e-5, RADIAL_TOL = 1e-8;
const mod = (j, m) => ((j % m) + m) % m;
const max = a => a.reduce((n, x) => Math.max(n, x), 0);
const signZeroKey = x => x === 0 ? 0 : x;
const wrapped = (x, low) => x - TAU * Math.floor((x - low) / TAU);
const bytesHash = x => hash(Buffer.from(JSON.stringify(x)));
const SCOPE = [
    ['SW2011', '4811427e99a684c8076a502f433c06c6887e1205bbe836d7c9acceb226471ca7', '0ba1207e61cdcd29335c79e6401fc021e7ffe370fa6a5b1152961c784ada1d44'],
    ['SW2022', '03b72028c5a3169a2af63cb3da896f5df1546641f6a660f583d27e39431a36a1', '01ed69254793cf83205b5b60fe5c7d87b6339460d6c1d9366f9295ede0d6cdd4']
];

function sphere(release, sha) {
    const root = path.join(fixtures, 'test files new', release, 'C14_sphere');
    const raw = fs.readFileSync(path.join(root, 'model.SLDPRT'));
    assert.equal(hash(raw), sha);
    const A = R.archive(raw);
    const sel = R.select(A, null);
    assert.equal(sel.ids.length, 1);
    assert.equal(sel.selected, 0);
    const row = R.sourceRows(A, sel, false).get(sel.selected);
    const head = R.graphSections(row, 'native');
    assert.equal(head.M.bodies.length, 1);
    assert.equal(head.M.bodies[0].type, 'solid');
    assert.equal(head.M.faces.length, 1);
    const [f] = head.M.faces, S = f.surface;
    assert.equal(S.type, 'sphere');
    assert(!f.loops.some(l => l.coedges.length));
    const [a, x, c] = [S.a, S.x, S.c].map(v => Array.from(v).map(signZeroKey));
    const y = G.cross(a, x).map(signZeroKey);
    for (const ax of [a, x, y]) assert(Math.abs(G.norm(ax) - 1) <= 1e-12);
    const ole = A.ole ? O.read(raw) : null;
    const entries = ole ? ole.entries : M.readDirectory(raw);
    const read = (name, limit = 1024 * 1024) => {
        assert(/^(Definition|Config-0|ModelStamps|DLUpdateStamp|DisplayLists)$/.test(name));
        const m = new RegExp('^(?:Contents/)?(?:_DL_VERSION_[0-9]+/)?' + name + '$');
        const matching = entries.filter(e => m.test(e.name));
        assert(matching.length <= 1);
        if (!matching.length) return null;
        const [e] = matching;
        if (ole) return Buffer.from(ole.stream(e));
        assert(e.size > 0 && e.size <= limit);
        const program = raw.subarray(e.dataStart, e.dataStart + e.compSize);
        let b;
        try { b = z.inflateRawSync(program, {maxOutputLength: e.size}); }
        catch { b = z.inflateSync(program, {maxOutputLength: e.size}); }
        assert.equal(b.length, e.size);
        assert.equal(M.crc32(b), e.crc);
        return b;
    };
    function u32(bytes, offset) { return bytes && offset + 4 <= bytes.length ? bytes.readUInt32LE(offset) : null; }
    const def = read('Definition'), config = read('Config-0');
    const defRoot = def.indexOf(Buffer.from('303da383c527ce11bfd400400513bb57', 'hex'));
    assert(defRoot === 16 || defRoot === 20);
    const defWords = [0, 4, 8, 12].map(j => u32(def, j));
    const k = Buffer.from('moTransRefPlaneData_c');
    const off = config?.indexOf(k) ?? -1;
    const decl = off >= 6 && config.readUInt16LE(off-6) === 0xffff &&
        config.readUInt16LE(off-4) === 1 && config.readUInt16LE(off-2) === k.length;
    const refWord = decl && config.indexOf(k, off + 1) < 0 ? u32(config, off + k.length + 16) : null;
    const stamps = [read('ModelStamps'), read('DLUpdateStamp')];
    const checkedStamps = [stamps[0]?.length === 12 ? u32(stamps[0], 4) : null,
                           stamps[1]?.length === 6 ? u32(stamps[1], 0) : null];
    const legacyHeader = {ole: A.ole, saveCode: A.code, displayCode: A.writer,
        nativeConfig: sel.selected, selector: sel.why, configCount: sel.ids.length,
        definitionRoot: defRoot, definitionWords: defWords, referenceWord: refWord,
        stampWords: checkedStamps, stampsEqual: checkedStamps.includes(null) ? null : checkedStamps[0] === checkedStamps[1],
        sameDisplayAndSaveCode: A.writer === A.code,
        chart: bytesHash([a, x, y, c, S.r, S.sense, f.sameSense])};
    const radius = S.r, diag = Math.sqrt(12) * radius;
    const grid = t => [TAU, Math.PI].map(sweep => Math.ceil(sweep / (4 * Math.asin(Math.sqrt(t / (2 * radius))))));
    const split = 0.05 * diag / (2 * defWords[0]);
    const report = {release, sha, ...legacyHeader, budget: {
        definitionSplit: grid(split), definitionNoSplit: grid(2 * split),
        fittedDisplayQ40: grid(0.025 * diag / (2 * 40)), fittedExportQ52: grid(0.025 * diag / (2 * 52))}};
    const readDisplay = () => A.ole ? O.displayLists(raw, z.inflateSync).bytes : read('DisplayLists', 16 * 1024 * 1024);
    return {readDisplay, report, radius, a, x, y, c, root};
}

function observedCache(S) {
    const faces = D.extractDisplayLists(S.readDisplay(), S.report.ole).faces;
    assert.equal(faces.length, 1);
    const [f] = faces, v = f.vertices, t = Array.from(f.triangleIndices);
    return {points: Array.from({length: v.length / 3}, (_, j) => Array.from(v.slice(3*j, 3*j+3))),
        triangles: t, strips: f.stripLengths.length};
}

function observedStl(S, expected) {
    const b = fs.readFileSync(path.join(S.root, 'model.STL'));
    assert.equal(hash(b), expected);
    const n = b.readUInt32LE(80);
    assert.equal(b.length, 84 + 50*n);
    const points = [], tri = [], intern = new Map();
    const moved = S.c.map((v, k) => Math.max(0, S.radius - v));
    for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) {
        const p = 96 + 50*i + 12*j;
        const key = b.subarray(p, p+12).toString('hex');
        if (!intern.has(key)) {
            intern.set(key, points.length);
            points.push(moved.map((m, k) => b.readFloatLE(p + 4*k) / 1000 - m));
        }
        tri.push(intern.get(key));
    }
    return {points, triangles: tri, digest: expected, moved};
}

const add = (m, k, v = 1) => m.set(k, (m.get(k) ?? 0) + v);
const unique = values => values.toSorted((a, b) => a - b).filter((x, j, sorted) => !j || x - sorted[j-1] > TOL);
const triple = a => a.join(':');
const unordered = a => a.toSorted((x, y) => x - y).join(':');
const rotate = a => {
    const i = a.indexOf(Math.min(...a));
    return [...a.slice(i), ...a.slice(0, i)].join(':');
};

function analyze(S, obs) {
    const table = obs.points.map(p => {
        const q = G.sub(p, S.c), x = G.dot(q, S.x), y = G.dot(q, S.y), axial = G.dot(q, S.a);
        const rho = Math.hypot(x, y), radius = Math.hypot(rho, axial);
        return {rho, radius, u: Math.atan2(y, x), v: Math.atan2(axial, rho)};
    });
    const regular = table.filter(p => p.rho > S.radius * TOL);
    const U = unique(regular.map(p => wrapped(p.u, -TOL))).length;
    const V = unique(table.map(p => p.v)).length - 1;
    const du = TAU/U, dv = Math.PI/V;
    const azError = (u, phase) => Math.abs(Math.atan2(Math.sin(U*(u-phase)), Math.cos(U*(u-phase))) / U);
    const sum = f => regular.reduce((t, p) => t + f(U*p.u), 0);
    const phase = Math.atan2(sum(Math.sin), sum(Math.cos))/U;
    const radialError = max(table.map(p => Math.abs(p.radius - S.radius)));
    const phaseErrors = [phase, 0, du/2].map(offset => regular.map(p => azError(p.u, offset)));
    const latError = max(table.map(p => Math.abs(p.v + Math.PI/2 - Math.round((p.v + Math.PI/2)/dv)*dv)));
    assert(radialError < RADIAL_TOL && latError < TOL && max(phaseErrors[0]) < TOL && max(phaseErrors[1]) < TOL);
    const addresses = table.map(p => {
        const j = Math.round((p.v + Math.PI/2)/dv);
        const pole = j === 0 || j === V;
        assert.equal(pole, p.rho <= S.radius * TOL);
        return [pole ? -1 : mod(Math.round(p.u/du), U), j];
    });
    const keys = addresses.map(([i, j]) => j === 0 ? 0 : j === V ? 1 + U*(V-1) : 1 + U*(j-1) + i);
    const ordered = [], canonical = [], un = [], cells = new Map(), poleCells = new Map();
    const diagonals = {};
    for (let k = 0; k < obs.triangles.length; k += 3) {
        const ids = obs.triangles.slice(k, k+3), stations = ids.map(i => addresses[i]);
        const aa = ids.map(i => keys[i]);
        assert(new Set(aa).size === 3);
        ordered.push(triple(aa)); canonical.push(rotate(aa)); un.push(unordered(aa));
        const az = [...new Set(stations.map(p => p[0]).filter(i => i >= 0))];
        assert.equal(az.length, 2);
        const left = mod(az[1] - az[0], U) === 1 ? az[0] : az[1];
        assert(az.includes(mod(left + 1, U)));
        const lat = [...new Set(stations.map(p => p[1]))].toSorted((x,y) => x-y);
        assert.equal(lat.length, 2); assert.equal(lat[1] - lat[0], 1);
        const cell = [left, lat[0]].join(':');
        if (lat[0] === 0 || lat[1] === V) { add(poleCells, cell); continue; }
        const diagonal = stations.some(([i,j]) => i === left && j === lat[0]) &&
            stations.some(([i,j]) => i === mod(left+1,U) && j === lat[1]) ? 'rising' : 'falling';
        const cc = cells.get(cell) ?? new Map();
        add(cc, diagonal); cells.set(cell, cc);
    }
    for (const c of cells.values()) {
        assert.equal(c.size, 1); assert.equal([...c.values()][0], 2);
        const [kind] = c.keys(); diagonals[kind] = (diagonals[kind] ?? 0) + 1;
    }
    assert.equal(cells.size, U*(V-2));
    assert.equal(poleCells.size, 2*U);
    assert([...poleCells.values()].every(n => n === 1));
    assert.equal(new Set(un).size, ordered.length);
    assert.equal(new Set(keys).size, U*(V-1)+2);
    const nontranslatedError = obs.moved ? max(obs.points.map(p =>
        Math.abs(G.norm(G.sub(G.add(p, obs.moved), S.c)) - S.radius))) : null;
    const report = {intervals: [U,V], triangles: ordered.length, strips: obs.strips ?? null,
        digest: obs.digest ?? null, regularCells: diagonals, poleFacets: poleCells.size,
        measuredPhaseRad: phase, maxAzimuthResidualRad: phaseErrors.map(max), maxLatitudeResidualRad: latError,
        maxRadiusResidualMetres: radialError, untranslatedRadiusResidualMetres: nontranslatedError,
        orderedAddressDigest: bytesHash(ordered), unorientedAddressSetDigest: bytesHash(un.toSorted()),
        uniqueAddresses: new Set(keys).size};
    return {ordered, canonical, un, report};
}

function compare(left, right) {
    assert.deepEqual(left.report.intervals, right.report.intervals);
    assert.equal(left.ordered.length, right.ordered.length);
    const matches = (a, b) => a.filter((q, i) => q === b[i]).length;
    const across = (a, b) => { const set = new Set(b); return a.filter(q => set.has(q)).length; };
    return {ordered: matches(left.ordered, right.ordered), cyclicOrdered: matches(left.canonical, right.canonical),
        unorientedOrdered: matches(left.un, right.un), triangleSetOriented: across(left.canonical, right.canonical),
        triangleSetUnoriented: across(left.un, right.un)};
}

const native = SCOPE.map(([release,sha]) => sphere(release,sha));
const report = native.map(s => s.report);
if (mode === 'source') console.log(JSON.stringify(report, null, 2));
else {
    assert.equal(mode, 'compare');
    const src = fs.readFileSync(snapshot);
    assert.deepEqual(JSON.parse(src), report);
    const display = native.map(s => analyze(s, observedCache(s)));
    const stl = native.map((s,i) => analyze(s, observedStl(s, SCOPE[i][2])));
    console.log(JSON.stringify({sourceSha: hash(src), source: report,
        samples: native.map((n,i) => ({release: n.report.release, display: display[i].report, stl: stl[i].report})),
        displayAcrossReleases: compare(...display), stlAcrossReleases: compare(...stl)}, null, 2));
}
