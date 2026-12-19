'use strict';
const path=require('node:path');
const assert=require('node:assert/strict');
const Z=require('node:zlib');
const {seeds}=require('./modern_schedule.cjs');
const mod=(a,n)=>(a%n+n)%n;
const TAU=2*Math.PI;
const pole=v=>v[0]<0;
const ident=v=>v.join(':');
const unordered=vs=>vs.map(ident).sort().join('|');

function loadReader(reader) {
    const P=require(path.resolve(reader,'src/parasolid/partition'));
    const XT=require(path.resolve(reader,'src/parasolid/xt'));
    const N=require(path.resolve(reader,'src/brep/native'));
    const OLE=require(path.resolve(reader,'src/container/ole'));
    const MODERN=require(path.resolve(reader,'src/container/modern'));
    const G=require(path.resolve(reader,'src/geom/eval'));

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


    function sphere(bytes) {
        const {m,schema,partition}=native(bytes);
        assert.equal(m.faces.length,1);
        const [f]=m.faces;
        assert.equal(f.surface.type,'sphere');
        assert(!f.loops.some(l=>l.coedges.length));
        return {S:f.surface,schema,partition};
    }
    return {G,sphere,evaluator};
}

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


function indicesOf(runs) {
    const indices=[];
    let base=0;
    for(const r of runs){
        for(let i=0;i+2<r.length;i++){
            const phase=i%2;
            indices.push(base+i+phase,base+i+1-phase,base+i+2);
        }
        base+=r.length;
    }
    return indices;
}

function predict(raw,U,V,api) {
    const {S,schema,partition}=api.sphere(raw);
    const schedule=seeds(U,V);
    const model=reconstruct(schedule,U,V,false);
    assert.equal(model.coverage,2*U*(V-1));
    return {S,schema,partition,schedule,model,points:model.runs.flat().map(api.evaluator(S,U,V)),indices:indicesOf(model.runs)};
}

module.exports={loadReader,reconstruct,indicesOf,predict};
