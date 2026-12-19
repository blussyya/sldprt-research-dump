'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const Z = require('node:zlib');
const {createHash} = require('node:crypto');
const [reader, training, holdout] = process.argv.slice(2);
const {native, classify, prediction} = require('./predict_grid.cjs');
const D = require(path.resolve(reader, 'src/display'));
const G = require(path.resolve(reader, 'src/geom/eval'));
const TAU = 2 * Math.PI;
const mod = (a, n) => (a % n + n) % n;
const pole = v => v[0] < 0;
const ident = v => v.join(':');
const unordered = vs => vs.map(ident).sort().join('|');
const bits = (a,b) => a.every((v,i) => Object.is(v,b[i]));
const noZeroSign = (a,b) => a.every((v,i) => v===b[i]);

function topology(U, V, rising) {
    const tris = [], byEdge = new Map(), byTri = new Map();
    const idx = (u,v) => [v === 0 || v === V ? -1 : mod(u,U), v];
    function add(vs) {
        const i = tris.length;
        tris.push(vs);
        byTri.set(unordered(vs), i);
        for (let k = 0; k < 3; k++) {
            const edge = unordered([vs[k], vs[(k+1)%3]]);
            if (!byEdge.has(edge)) byEdge.set(edge, []);
            byEdge.get(edge).push(i);
        }
    }
    for (let u=0; u<U; u++) {
        add([idx(u,0), idx(u,1), idx(u+1,1)]);
        for (let v=1; v<V-1; v++) {
            const a=idx(u,v), b=idx(u+1,v), c=idx(u+1,v+1), d=idx(u,v+1);
            if (rising) {add([a,b,c]);add([a,c,d]);} else {add([a,b,d]);add([b,c,d]);}
        }
        add([idx(u,V),idx(u,V-1),idx(u+1,V-1)]);
    }
    assert([...byEdge.values()].every(s => s.length === 2));
    return {tris,byEdge,byTri};
}

function reconstruct(seeds, U, V, rising = true) {
    const {tris,byEdge,byTri} = topology(U,V,rising);
    const used = new Set(), runs = [];
    for (const supplied of seeds.slice().reverse()) {
        const vs = supplied.slice();
        const start = byTri.get(unordered(vs));
        if (start === undefined || used.has(start)) {
            runs.unshift([]);
            continue;
        }
        used.add(start);
        if (!pole(vs[1])) {
            while (!pole(vs.at(-1))) {
                const edge = unordered(vs.slice(-2));
                const other = byEdge.get(edge).find(k => !used.has(k));
                if (other === undefined) break;
                const v = tris[other].find(q => !vs.slice(-2).some(p => ident(q) === ident(p)));
                assert(v);
                vs.push(v);
                used.add(other);
            }
        }
        runs.unshift(vs);
    }
    return {runs, coverage:used.size};
}

function decodeSaved(S,F,U,V) {
    const Y = G.cross(S.a,S.x), positions=[], addr=[];
    let residual = 0;
    for (let k=0; k<F.vertexCount; k++) {
        const p = Array.from(F.vertices.slice(3*k,3*k+3)), v = G.sub(p,S.c);
        const x=G.dot(v,S.x), y=G.dot(v,Y), h=G.dot(v,S.a);
        const u=Math.atan2(y,x), w=Math.atan2(h,Math.hypot(x,y));
        const ri=Math.round(u*U/TAU), j=Math.round((w+Math.PI/2)*V/Math.PI);
        residual=Math.max(residual,Math.abs(w-(j*Math.PI/V-Math.PI/2)));
        if (j>0 && j<V) residual=Math.max(residual, Math.abs(u-ri*TAU/U));
        positions.push(p);
        addr.push([j===0||j===V?-1:mod(ri,U),j]);
    }
    return {positions,addr,residual};
}

function rotations(n, origin, step) {
    const dc=Math.cos(step), ds=Math.sin(step);
    let c=Math.cos(origin), s=Math.sin(origin);
    return Array.from({length:n},()=> {
        const pair=[c,s];
        [c,s]=[c*dc-s*ds,s*dc+c*ds];
        return pair;
    });
}

function evaluator(S,U,V) {
    const Y=G.cross(S.a,S.x), az=rotations(U,0,TAU/U);
    const axial=rotations(V+1,Math.PI,-S.sense*Math.PI/V);
    return ([i,j]) => {
        const [ct,st]=az[Math.max(i,0)], r=S.r*Math.cos(-Math.PI/2+j*(Math.PI/V));
        const z=S.r*axial[j][0];
        return S.c.map((p,k)=>Math.fround(p+(S.x[k]*ct+Y[k]*st)*r+S.a[k]*z));
    };
}

function check(model, saved, face, S, U, V) {
    const positions=model.runs.flat(), evaluate=evaluator(S,U,V);
    const xyz=positions.map(evaluate), triangles=[], offsets=[];
    let base=0;
    for (const run of model.runs) {
        offsets.push(base);
        for (let i=0; i<run.length-2; i++) {
            const p=i%2;
            triangles.push(base+i+p,base+i+1-p,base+i+2);
        }
        base+=run.length;
    }
    const out={predictedCoverage:model.coverage, predictedVertices:xyz.length,
        predictedTriangles:triangles.length/3, exactStripLengths:0, exactRawIndices:0, exactRawBits:0,
        coordinatesIgnoringZeroSign:0, exactOrderedTriangles:0, exactTriangleBits:0,
        exactTriangleCoordinatesIgnoringZeroSign:0,maxMetres:0};
    for (let k=0; k<face.stripLengths.length; k++)
        out.exactStripLengths+=Number(face.stripLengths[k]===model.runs[k]?.length);
    for (let k=0; k<Math.min(positions.length, saved.addr.length); k++) {
        out.exactRawIndices+=Number(ident(positions[k])===ident(saved.addr[k]));
        out.exactRawBits+=Number(bits(xyz[k],saved.positions[k]));
        out.coordinatesIgnoringZeroSign+=Number(noZeroSign(xyz[k],saved.positions[k]));
        out.maxMetres=Math.max(out.maxMetres,Math.hypot(...G.sub(xyz[k],saved.positions[k])));
    }
    for (let k=0; k+2<Math.min(triangles.length, face.triangleIndices.length); k+=3) {
        const wanted=Array.from(face.triangleIndices.slice(k,k+3));
        const predicted=triangles.slice(k,k+3);
        out.exactOrderedTriangles+=Number(predicted.every((p,i)=>ident(positions[p])===ident(saved.addr[wanted[i]])));
        out.exactTriangleBits+=Number(predicted.every((p,i)=>bits(xyz[p],saved.positions[wanted[i]])));
        out.exactTriangleCoordinatesIgnoringZeroSign+=Number(predicted.every((p,i)=>noZeroSign(xyz[p],saved.positions[wanted[i]])));
    }
    return out;
}

function read(file) {
    const raw=fs.readFileSync(file);
    const {m,schema}=native(raw), c=classify(m);
    assert.equal(c.family,'sphere');
    const [S]=m.faces.map(f=>f.surface);
    const grid=prediction(46,c.diagonal,c.rays);
    const [U,V]=grid;
    const {faces}=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
    assert.equal(faces.length,1);
    const [face]=faces, records=decodeSaved(S,face,U,V);
    return {sha:createHash('sha256').update(raw).digest('hex'), schema, c, S, grid, face, records};
}

const a=read(training);
assert(a.records.residual<1e-5);
const seeds=[];
let at=0;
for (const length of a.face.stripLengths) {
    seeds.push(a.records.addr.slice(at,at+3));
    at+=length;
}
assert.equal(at,a.records.addr.length);
const b=read(holdout);
assert.notEqual(a.sha,b.sha);
assert.deepEqual(a.grid,b.grid);
// The saved strip list of the holdout supplies no starts or lengths to reconstruction.
const [U,V]=b.grid;
const results=Object.fromEntries([
    ['legacyTrainingSeeds',reconstruct(seeds,U,V)],
    ['oneSectorShift',reconstruct(seeds.map(s=>s.map(([i,j])=>[i<0?i:mod(i+1,U),j])),U,V)],
    ['fallingDiagonal',reconstruct(seeds,U,V,false)]
].map(([name,model])=>[name,check(model,b.records,b.face,b.S,U,V)]));
console.log(JSON.stringify({
    training:{sha:a.sha,schema:a.schema,grid:a.grid,radiusMetres:a.S.r,
        seedDigest:createHash('sha256').update(JSON.stringify(seeds)).digest('hex')},
    holdout:{sha:b.sha,schema:b.schema,grid:b.grid,radiusMetres:b.S.r,rawPositions:b.face.vertexCount,
        strips:b.face.stripLengths.length,triangles:b.face.triangleIndices.length/3,
        maxAddressResidualRad:b.records.residual},
    results
},null,2));
