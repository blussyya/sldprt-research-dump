'use strict';
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,...files]=process.argv.slice(2);
const P=require(path.resolve(reader,'src/parasolid/partition'));
const N=require(path.resolve(reader,'src/brep/native'));
const D=require(path.resolve(reader,'src/display'));
const M=require(path.resolve(reader,'src/container/modern'));

const rows=[];
for(const file of files){
    const raw=fs.readFileSync(file);
    const streams=P.streams(raw),declared=new Set();
    for(const stream of Object.keys(streams)) {
        const hit=/_MO_VERSION_(\d+)/.exec(stream);
        if(hit)declared.add(+hit[1]);
    }
    const model=P.readBody(raw), B=N.build(model.parsed);
    const sphere=B.faces.filter(f=>f.surface.type==='sphere');
    const d=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
    rows.push({sha:createHash('sha256').update(raw).digest('hex'),ole:M.isOLE2(raw),
        schema:model.parsed.header.schema,declaredSaveCodes:[...declared].sort((a,b)=>a-b),
        displayWriter:M.displayListsVersion(streams),faceCount:B.faces.length,
        nativeSphereFaces:sphere.map(f=>({id:f.displayId,loops:f.loops.map(l=>l.coedges.length),radiusMetres:f.surface.r})),
        savedFaces:d.faces.map(f=>({vertices:f.vertexCount,strips:f.stripLengths.length,
            triangles:f.triangleIndices.length/3}))});
}
console.log(JSON.stringify(rows.sort((a,b)=>a.sha.localeCompare(b.sha)),null,2));
