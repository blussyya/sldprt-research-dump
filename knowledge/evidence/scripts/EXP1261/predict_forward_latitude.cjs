'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const [reader,legacy,modern,file,uArg,vArg]=process.argv.slice(2);
const U=+uArg,V=+vArg;
assert(Number.isInteger(U)&&U>=3&&Number.isInteger(V)&&V>=2);
const L=require(path.resolve(legacy,'native_sphere_core.cjs'));
const M=require(path.resolve(modern,'modern_sphere_core.cjs'));
const legacyReader=L.loadReader(reader),modernReader=M.loadReader(reader);
const raw=fs.readFileSync(file),{S,schema,partition}=legacyReader.sphere(raw);
const Y=legacyReader.G.cross(S.a,S.x),du=2*Math.PI/U,dv=Math.PI/V;
const digest=b=>createHash('sha256').update(b).digest('hex');
function rotation(n,origin,step){
    const dc=Math.cos(step),ds=Math.sin(step);
    let c=Math.cos(origin),s=Math.sin(origin);
    return Array.from({length:n},()=>{
        const p=[c,s];
        [c,s]=[c*dc-s*ds,s*dc+c*ds];
        return p;
    });
}
const az=rotation(U,0,du),lat=rotation(V+1,-Math.PI/2,dv);
function point([u,v]){
    const [c,s]=az[Math.max(u,0)], phi=-Math.PI/2+v*dv;
    const r=S.r*Math.cos(phi), z=S.r*(v===0||v===V?Math.sin(phi):lat[v][1]);
    return S.c.map((q,k)=>Math.fround(q+(S.x[k]*c+Y[k]*s)*r+S.a[k]*z));
}
function pointBytes(addrs){
    const b=Buffer.alloc(addrs.length*12);
    addrs.forEach((a,i)=>point(a).forEach((q,k)=>b.writeFloatLE(q,i*12+k*4)));
    return b;
}
const chart=[[-1,0],[-1,V]];
for(let j=1;j<V;j++)for(let i=0;i<U;i++)chart.push([i,j]);
const orders={};
for(const [name,core,api] of [['legacy',L,legacyReader],['modern',M,modernReader]]){
    try {
        const expected=core.predict(raw,U,V,api),a=expected.model.runs.flat();
        const b=Buffer.alloc(expected.indices.length*4);
        expected.indices.forEach((q,i)=>b.writeUInt32LE(q,i*4));
        orders[name]={addressRecords:a.length,indexSHA256:digest(b),positionSHA256:digest(pointBytes(a))};
    }catch(e){assert(e.code==='ERR_ASSERTION');orders[name]={rejected:true};}
}
console.log(JSON.stringify({sha:digest(raw),schema,partition,grid:[U,V],uniqueChartSize:chart.length,
    uniqueChartPositionsSHA256:digest(pointBytes(chart)),orders},null,2));
