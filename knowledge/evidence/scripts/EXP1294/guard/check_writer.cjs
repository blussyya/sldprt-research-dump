'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const z = require('node:zlib');
const {execFileSync} = require('node:child_process');
const [reader0, evidence0, frozen, ...roots] = process.argv.slice(2);
const reader = path.resolve(reader0), evidence = path.resolve(evidence0);
const {hash, library} = require(evidence + '/EXP1284/native_selection.cjs');
const {isOLE2, crc32} = require(reader + '/src/container/modern');
const {displayLists} = require(reader + '/src/container/ole');
const {extractDisplayLists} = require(reader + '/src/display');
const G = require(reader + '/src/geom/eval');
const R = library(reader, evidence);
const tau = 2 * Math.PI, tol = 1e-5;
const rawLabels = fs.readFileSync(frozen), labels = JSON.parse(rawLabels);
const training = new Set(labels.training.map(r => r.sha));
const guess = new Map(labels.training.map(r => [r.writer, r.diagonal]));
const controls = new Map(Object.entries(labels.namedPublicControls).map(([k,v]) => [v,k]));
const pd = fs.readFileSync(evidence + '/EXP1292/pairs-frozen.json');
const pairFile = evidence + '/EXP1292/pair-results.json.xz';
const prov = JSON.parse(execFileSync('xz', ['-dc', pairFile]));
assert.equal(hash(pd), prov.frozenPairSha);
const verified = new Set(prov.verifiedOutputs.map(p => p.part));
assert.equal(verified.size, 62);
const modulo = (n,m) => ((n%m)+m)%m;
const count = (m, t) => { m[t] = (m[t] ?? 0) + 1; };
const group = vals => {
    const out = [];
    for (const v of vals.toSorted((a,b) => a-b)) if (!out.length || v-out.at(-1) > tol) out.push(v);
    return out;
};

function head(A) {
    if (!A) return {state:'noArchive'};
    const selected = R.select(A, null);
    if (selected.ids.length !== 1 || selected.selected === null) return {state:'notOneSelectedConfig'};
    const scope = R.sourceRows(A, selected, false).get(selected.selected);
    const native = R.graphSections(scope, 'native')?.M;
    if (!native) return {state:'unreadableNativeHead'};
    if (native.bodies.length !== 1 || native.bodies[0].type !== 'solid' || native.faces.length !== 1)
        return {state:'notOneSolidAndOneFace'};
    const f = native.faces[0], s = f.surface;
    if(s.type !== 'sphere' || f.loops.some(l => l.coedges.length)) return {state:'notOneWholeSphere'};
    return {state:'nativeWholeSphere', s};
}

function cached(raw, A) {
    if (isOLE2(raw)) return extractDisplayLists(displayLists(raw, z.inflateSync).bytes, true).faces;
    const match = A.names.filter(x=>/(?:^|\/)DisplayLists$/i.test(x));
    assert.equal(match.length,1);
    const e = A.by.get(match[0]);
    assert(e.size <= 16 * 1024 * 1024);
    const packed = raw.subarray(e.dataStart, e.dataStart+e.compSize);
    let b;
    try { b = z.inflateRawSync(packed, {maxOutputLength:e.size}); }
    catch { b = z.inflateSync(packed, {maxOutputLength:e.size}); }
    assert.equal(b.length,e.size);
    assert.equal(crc32(b),e.crc);
    return extractDisplayLists(b,false).faces;
}

function label(raw, A, s) {
    const fs = cached(raw, A);
    assert.equal(fs.length, 1);
    const [f] = fs;
    assert(f.edgeAnnotations.every(e => !e.id));
    const y = G.cross(s.a, s.x), pts = [];
    let maxPosResidual=0;
    for (let j = 0; j < f.vertices.length; j += 3) {
        const p = G.sub(Array.from(f.vertices.slice(j,j+3)),s.c);
        const [a,b,c] = [s.x,y,s.a].map(axis=>G.dot(p,axis));
        const q = Math.hypot(a,b), t = Math.atan2(b,a);
        maxPosResidual=Math.max(maxPosResidual,Math.abs(Math.hypot(q,c)-s.r));
        pts.push([t-tau*Math.floor((t+tol)/tau),Math.atan2(c,q),q > s.r * tol]);
    }
    const az = group(pts.filter(p=>p[2]).map(p=>p[0])), lat = group(pts.map(p=>p[1]));
    const U=az.length, V=lat.length-1, du=tau/U, dv=Math.PI/V;
    assert(U>=3 && V>=3);
    assert(maxPosResidual<=1e-8);
    const ids = new Set(), addresses = [];
    let err=0;
    for (const [a,b,nonpole] of pts) {
        const i=Math.round(a/du), j=Math.round((b+Math.PI/2)/dv);
        assert.equal(nonpole,j>0 && j<V);
        err=Math.max(err,Math.abs(b+Math.PI/2-j*dv),nonpole ? Math.abs(a-i*du) : 0);
        const q=[nonpole ? modulo(i,U) : -1,j];
        addresses.push(q); ids.add(q.join(':'));
    }
    assert(err<tol);
    assert.equal(ids.size,U*(V-1)+2);
    const facets = new Set(), poles = new Map(), regular = new Map();
    for (let j=0;j<f.triangleIndices.length;j+=3) {
        const t = Array.from(f.triangleIndices.slice(j,j+3), k=>addresses[k]);
        assert.equal(new Set(t.map(p=>p.join(':'))).size,3);
        facets.add(t.map(p=>p.join(':')).toSorted().join('/'));
        const columns=new Set(t.filter(p=>p[0]>=0).map(p=>p[0]));
        const rows=new Set(t.map(p=>p[1]));
        assert.equal(columns.size,2); assert.equal(rows.size,2);
        const bottom=Math.min(...rows); assert(rows.has(bottom+1));
        const left=[...columns].find(c=>columns.has(modulo(c+1,U))); assert(left!==undefined);
        const right=modulo(left+1,U), cell = left+':'+bottom;
        if(bottom===0||bottom===V-1) {
            poles.set(cell,(poles.get(cell)??0)+1);
            continue;
        }
        const rises=t.some(([x,y])=>x===left&&y===bottom)&&t.some(([x,y])=>x===right&&y===bottom+1);
        const falls=t.some(([x,y])=>x===right&&y===bottom)&&t.some(([x,y])=>x===left&&y===bottom+1);
        assert(rises!==falls);
        const c=regular.get(cell)??{rising:0,falling:0};
        c[rises?'rising':'falling']++;
        regular.set(cell,c);
    }
    assert.equal(facets.size,f.triangleIndices.length/3);
    assert.equal(poles.size,2*U); assert([...poles.values()].every(x=>x===1));
    assert.equal(regular.size,U*(V-2));
    const diags={rising:0,falling:0};
    for(const c of regular.values()) {
        assert((c.rising===2&&c.falling===0)||(c.rising===0&&c.falling===2));
        diags[c.rising===2?'rising':'falling']++;
    }
    return {chart:[U,V],maxAddressErrorRadians:err,maxRadiusErrorMetres:maxPosResidual,
        facets:facets.size,poleFacets:poles.size,diags,diagonal:diags.rising===0?'falling':diags.falling===0?'rising':'mixed'};
}

const seen = new Set(), statuses = {}, allWriters = {}, candidates = [], named = new Set();
let duplicates=0, files=0, unreadable=0, verifiedParts=0;
for (const root of roots) {
    const filesHere = fs.statSync(root).isFile() ? [root] : fs.readdirSync(root,{recursive:true}).sort()
        .filter(f=>/\.sldprt$/i.test(f)&&!f.split(path.sep).includes('not-a-part')).map(f=>path.join(root,f));
    for (const filename of filesHere) {
        if(!/\.sldprt$/i.test(filename)) continue;
        files++;
        const raw=fs.readFileSync(filename),sha=hash(raw);
        if(seen.has(sha)) {duplicates++; continue;}
        seen.add(sha);
        let a, result;
        try {a=R.archive(raw);} catch { unreadable++; }
        if(a) count(allWriters,a.writer??'unlabelled');
        const inVerified=verified.has(sha);
        if(inVerified) verifiedParts++;
        const namedControl=controls.get(sha)??null;
        if(namedControl) named.add(namedControl);
        const target=guess.has(a?.writer);
        if(!inVerified&&!namedControl&&!target) continue;
        try {result=head(a);} catch {result={state:'malformedNativeHead'};}
        if(target) count(statuses[a.writer]??={},result.state);
        if(result.state!=='nativeWholeSphere'&&!namedControl) continue;
        let display;
        if(result.s) try {display={state:'exactFullChart',...label(raw,a,result.s)};}
                    catch(e) {display={state:'rejectedChart',error:e.code??e.name};}
        const expected=guess.get(a?.writer)??null;
        candidates.push({sha,sourceKnown:namedControl,saveCode:a?.code??null,writer:a?.writer??null,
            training:training.has(sha),verifiedStl:inVerified, native:result.state,display:display??null,
            predicted:expected,matches:expected&&display?.diagonal ? display.diagonal===expected : null});
    }
}
assert.equal(named.size,controls.size);
assert.equal(verifiedParts,verified.size);
const whole=candidates.filter(x=>x.native==='nativeWholeSphere');
const heldOut=whole.filter(r=>!r.training&&r.predicted!==null);
const inventory={files,unique:seen.size,duplicates,unreadable,allWriters,labelledNative:statuses,
    verifiedStlParts:verifiedParts,verifiedStlNativeWholeSpheres:whole.filter(x=>x.verifiedStl).map(x=>x.sha),
    heldOutSameCodeNativeWholeSpheres:heldOut.length,heldOutSameCodeFullCharts:heldOut.filter(x=>x.display?.state==='exactFullChart').length,
    heldOutSameCodeMatches:heldOut.filter(x=>x.matches===true).length,heldOutSameCodeMisses:heldOut.filter(x=>x.matches===false).length};
console.log(JSON.stringify({labelsSha:hash(rawLabels),inventory,candidates:candidates.sort((a,b)=>a.sha.localeCompare(b.sha))},null,2));
