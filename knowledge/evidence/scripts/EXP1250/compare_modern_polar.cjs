'use strict';
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {loadReader,predict}=require('./modern_sphere_core.cjs');
const [reader,u,v,...inputs]=process.argv.slice(2);
const api=loadReader(reader), {G}=api, U=+u, V=+v, TAU=2*Math.PI;
const D=require(path.resolve(reader,'src/display'));
const mod=(a,n)=>(a%n+n)%n;
const same=(a,b)=>a.every((n,i)=>Object.is(n,b[i]));

function rotations(n,origin,step){
    let c=Math.cos(origin),s=Math.sin(origin);
    const cc=Math.cos(step),ss=Math.sin(step);
    return Array.from({length:n},()=>{
        const p=[c,s];
        [c,s]=[c*cc-s*ss,s*cc+c*ss];
        return p;
    });
}

function compare(raw){
    const {S,schema,model,indices}=predict(raw,U,V,api);
    const neighbours=model.runs.flatMap(run=>run.map(([u,v],i)=>{
        if(u>=0)return u;
        const pair=i===0?run.slice(1,3):i===run.length-1?run.slice(-3,-1):[run[i-1],run[i+1]];
        const [a,b]=pair.map(p=>p[0]);
        assert(a>=0&&b>=0);
        const lo=mod(b-a,U)===1?a:b;
        assert.equal(mod(lo+1,U),lo===a?b:a);
        return v===V?lo+1:lo;
    }));
    const {faces}=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
    assert.equal(faces.length,1);
    const [F]=faces;
    assert.equal(indices.length,F.triangleIndices.length);
    assert(indices.every((n,i)=>n===F.triangleIndices[i]));
    const addrs=model.runs.flat();
    assert.equal(addrs.length,F.vertexCount);
    const Y=G.cross(S.a,S.x);
    const az=rotations(U,0,TAU/U);
    const dv=Math.PI/V;
    const dr=Array.from({length:V+1},(_,i)=>Math.sin(-Math.PI/2+i*dv));
    const neg=rotations(V+1,Math.PI,-dv).map(x=>x[0]);
    const pos=rotations(V+1,Math.PI,dv).map(x=>x[0]);
    let t=0;
    const scalar=Array.from({length:U+1},(_,i)=>{
        const angle=i===U?TAU:t;
        t+=TAU/U;
        return [Math.cos(angle),Math.sin(angle)];
    });
    const variants={senseSelected:S.sense>0?neg:pos,fixedNegative:neg,fixedPositive:pos,directLatitude:dr};
    const results={};
    for(const [mode,axial] of Object.entries(variants)){
        const matched=[], mismatchRows={}, badAxes=[0,0,0], maxMetres=[0,0,0];
        const positionBytes=Buffer.alloc(12*addrs.length);
        let normalRecords=0, maxNormalError=0;
        const normalMisses={};
        for(let i=0;i<addrs.length;i++){
            const [u,v]=addrs[i], [ct,st]=az[Math.max(0,u)], cv=Math.cos(-Math.PI/2+v*dv);
            const r=S.r*cv, z=S.r*axial[v];
            const q=S.c.map((p,k)=>Math.fround(p+(S.x[k]*ct+Y[k]*st)*r+S.a[k]*z));
            q.forEach((v,k)=>positionBytes.writeFloatLE(v,12*i+4*k));
            const wanted=Array.from(F.vertices.slice(3*i,3*i+3));
            const exact=same(q,wanted);
            matched.push(exact);
            if(!exact)mismatchRows[v]=(mismatchRows[v]??0)+1;
            for(let k=0;k<3;k++){
                badAxes[k]+=Number(!Object.is(q[k],wanted[k]));
                maxMetres[k]=Math.max(maxMetres[k],Math.abs(q[k]-wanted[k]));
            }
            const [cn,sn]=u<0?scalar[neighbours[i]]:[ct,st];
            const normal=S.a.map((a,k)=>Math.fround((S.x[k]*cn+Y[k]*sn)*cv+a*axial[v])).map(x=>x===0?0:x);
            const wn=Array.from(F.normals.slice(3*i,3*i+3));
            if(same(normal,wn))normalRecords++;
            else normalMisses[v]=(normalMisses[v]??0)+1;
            maxNormalError=Math.max(maxNormalError,...normal.map((x,k)=>Math.abs(x-wn[k])));
        }
        let exactTriangles=0;
        for(let j=0;j<indices.length;j+=3)
            exactTriangles+=Number(indices.slice(j,j+3).every(i=>matched[i]));
        results[mode]={records:matched.filter(Boolean).length,
            trianglePositionTriples:exactTriangles,mismatchRows,badAxes,maxMetres,
            positionSHA256:createHash('sha256').update(positionBytes).digest('hex'),normalRecords,normalMisses,maxNormalError};
    }
    return {sha:createHash('sha256').update(raw).digest('hex'),schema,sense:S.sense,nativeAxis:S.a,
        exactOrderedIndices:indices.length/3,rawPositionCount:addrs.length,
        observedPositionsSHA256:createHash('sha256').update(Buffer.from(F.vertices.buffer,F.vertices.byteOffset,F.vertices.byteLength)).digest('hex'),results};
}

console.log(JSON.stringify(inputs.map(f=>compare(fs.readFileSync(f))),null,2));
