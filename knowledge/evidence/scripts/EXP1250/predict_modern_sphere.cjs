'use strict';
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const {loadReader,predict}=require('./modern_sphere_core.cjs');
const [reader,u,v,file,...opts]=process.argv.slice(2);
const U=Number(u), V=Number(v), raw=fs.readFileSync(file);
const expected=predict(raw,U,V,loadReader(reader));
const {S,schema,partition,model,points,indices}=expected;
function hash(values,writer){
    const bytes=Buffer.alloc(4*values.length);
    for(let i=0;i<values.length;i++)bytes[writer](values[i],4*i);
    return createHash('sha256').update(bytes).digest('hex');
}
const report={file:createHash('sha256').update(raw).digest('hex'),grid:[U,V],schema,partition,
    radiusMetres:S.r,vertexCount:points.length,triangleCount:indices.length/3,
    stripLengths:model.runs.map(r=>r.length),positionsSHA256:hash(points.flat(),'writeFloatLE'),
    indicesSHA256:hash(indices,'writeUInt32LE')};
// Hex retains signed zero when a caller requests the generated buffers.
if(opts.includes('--mesh')){
    const buf=Buffer.alloc(12*points.length+4*indices.length);
    for(let i=0;i<points.length;i++)for(let k=0;k<3;k++)buf.writeFloatLE(points[i][k],12*i+4*k);
    for(let i=0;i<indices.length;i++)buf.writeUInt32LE(indices[i],12*points.length+4*i);
    report.meshHex=buf.toString('hex');
}
console.log(JSON.stringify(report,null,2));
