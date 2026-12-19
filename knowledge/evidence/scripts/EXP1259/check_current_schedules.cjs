'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [reader,legDir,modDir,nativeReport,file]=process.argv.slice(2);
const L=path.resolve(legDir),M=path.resolve(modDir);
const {loadReader,reconstruct,indicesOf}=require(path.join(L,'native_sphere_core.cjs'));
const D=require(path.resolve(reader,'src/display'));
const {G,sphere}=loadReader(reader);
const sha=b=>createHash('sha256').update(b).digest('hex');
const raw=fs.readFileSync(file),digest=sha(raw);
const row=fs.readFileSync(nativeReport,'utf8').trim().split(/\n/).map(JSON.parse).find(x=>x.sha===digest);
assert(row&&row.status==='predicted');
const [U,V]=row.splitCounts;
const {S,schema,partition}=sphere(raw);
assert.equal(partition,row.partition);assert.equal(schema,row.schema);
assert.equal(S.r,row.sphere.radiusMetres);
const frozen=[
    ['legacy',path.join(L,'legacy_schedule.cjs'),true,
        'c0a24fefb70b172e1b7d586fe5e9d0c83c212c0334af542e3705db8a6e85a592'],
    ['modern',path.join(M,'modern_schedule.cjs'),false,
        'e577a68d7efeec62b20558280db45a9485dbc9f5062ec0bf1a83b45c7ce4fd65']
];
const mod=(a,n)=>(a%n+n)%n;
function measured(name,call){
    try {return {status:'generated',result:call()};}
    catch(e){
        assert(e.code==='ERR_ASSERTION');
        let reason='grid guard';
        if(typeof e.actual==='number'&&typeof e.expected==='number')reason='seed-count assertion';
        return {status:'rejected',reason,actual:e.actual,expected:e.expected};
    }
}
function altered(src,removeSize){
    const pattern=/U\s*===\s*2\s*\*\s*V/;
    assert.equal(src.split(pattern).length,2);
    let working=src.replace(pattern,'U===2*V-1');
    if(removeSize){
        assert(working.includes('assert.equal(rev.length,8*V-14);'));
        working=working.replace('assert.equal(rev.length,8*V-14);','');
    }
    const exp={exports:{}};
    new Function('require','module',working)(require,exp);
    return exp.exports.seeds;
}
const outcomes={},comparisons=[];
for(const [label,location,rising,wantedSHA] of frozen){
    const src=fs.readFileSync(location,'utf8');assert.equal(sha(src),wantedSHA);
    const original=require(location).seeds;
    const attempt=measured('frozen',()=>original(U,V));
    outcomes[label]={seedCodeSHA256:wantedSHA,frozenSchedule:
        attempt.status==='generated'?{status:attempt.status,seeds:attempt.result.length}:attempt};
    if(attempt.status==='generated'){
        comparisons.push([label+' frozen',reconstruct(attempt.result,U,V,rising)]);
        continue;
    }
    if(U!==2*V-1)continue;
    const parityOnly=measured('parity only',()=>altered(src,false)(U,V));
    outcomes[label].parityOnly=parityOnly.status==='generated'?{status:parityOnly.status,seeds:parityOnly.result.length}:parityOnly;
    if(parityOnly.status==='generated')comparisons.push([label+' parity guard only',reconstruct(parityOnly.result,U,V,rising)]);
    else if(label==='modern'){
        const relaxed=altered(src,true)(U,V);
        comparisons.push(['modern parity and seed-count guards only',reconstruct(relaxed,U,V,rising)]);
        outcomes[label].relaxedSeedCount=relaxed.length;
    }
    const wrapped=original(2*V,V).map(t=>t.map(([i,j])=>[i<0?i:mod(i,U),j]));
    comparisons.push([label+' even seeds wrapped to odd grid',reconstruct(wrapped,U,V,rising)]);
}
const evenMesh=Array.from({length:U},(_,i)=>[[-1,0],[mod(i+1,U),1],[i,1]]);
comparisons.push(['straight meridians, falling',reconstruct(evenMesh,U,V,false)]);

const {faces}=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
assert.equal(faces.length,1);
const [F]=faces,tau=2*Math.PI,Y=G.cross(S.a,S.x);
const observedXYZ=[],addresses=[];
let maxRadians=0;
for(let i=0;i<F.vertexCount;i++){
    const p=Array.from(F.vertices.slice(3*i,3*i+3)),q=G.sub(p,S.c);
    const X=G.dot(q,S.x),y=G.dot(q,Y),z=G.dot(q,S.a);
    const a=Math.atan2(y,X),b=Math.atan2(z,Math.hypot(X,y));
    const u=Math.round(a*U/tau),v=Math.round((b+Math.PI/2)*V/Math.PI);
    maxRadians=Math.max(maxRadians,Math.abs(b-(-Math.PI/2+v*Math.PI/V)));
    if(v!==0&&v!==V)maxRadians=Math.max(maxRadians,Math.abs(a-u*tau/U));
    addresses.push([v===0||v===V?-1:mod(u,U),v]);observedXYZ.push(p);
}
assert(maxRadians<1e-5);
function evaluate([i,j]){
    const a=Math.max(0,i)*tau/U,b=-Math.PI/2+j*(Math.PI/V),c=Math.cos(a),s=Math.sin(a),r=S.r*Math.cos(b);
    return S.c.map((p,k)=>Math.fround(p+(S.x[k]*c+Y[k]*s)*r+S.a[k]*(S.r*Math.sin(b))));
}
function arrayHash(xs,writer){
    const buf=Buffer.alloc(xs.length*4);
    xs.forEach((n,i)=>buf[writer](n,4*i));
    return sha(buf);
}
const bits=(a,b)=>a.every((x,k)=>Object.is(x,b[k]));
const id=a=>a.join(':');
const chartKey=a=>a.map(id).join('|');
const cyclic=a=>[0,1,2].map(k=>chartKey(a.slice(k).concat(a.slice(0,k)))).sort()[0];
const wTris=[];
for(let k=0;k<F.triangleIndices.length;k+=3)
    wTris.push(Array.from(F.triangleIndices.slice(k,k+3),i=>addresses[i]));
const wSet=new Set(wTris.map(cyclic)),diagonals=new Map();
for(const t of wTris)for(let k=0;k<3;k++){
    const [a,b]=[t[k],t[(k+1)%3]];
    if(a[0]<0||b[0]<0||a[0]===b[0]||a[1]===b[1])continue;
    const u=mod(b[0]-a[0],U);
    assert(u===1||u===U-1);
    const dir=(u===1?1:-1)*Math.sign(b[1]-a[1]);
    diagonals.set([id(a),id(b)].sort().join('|'),dir);
}
const result={sha:digest,schema,partition,sourceGrid:[U,V],outcomes,
    reference:{positions:addresses.length,distinctAddresses:new Set(addresses.map(id)).size,strips:F.stripLengths.length,
        triangles:wTris.length,maxRadians,risingDiagonals:[...diagonals.values()].filter(x=>x>0).length,
        fallingDiagonals:[...diagonals.values()].filter(x=>x<0).length,
        exactPositionsByMeasuredAddress:addresses.filter((v,k)=>bits(evaluate(v),observedXYZ[k])).length,
        indicesSHA256:arrayHash(Array.from(F.triangleIndices),'writeUInt32LE'),
        signedPositionsSHA256:arrayHash(observedXYZ.flat(),'writeFloatLE')},tests:{}};
for(const [label,p] of comparisons){
    const positions=p.runs.flat(),indices=indicesOf(p.runs), t=[];
    for(let k=0;k<indices.length;k+=3)t.push(indices.slice(k,k+3).map(i=>positions[i]));
    const exactOrdered=[];let indexTriples=0, firstIndexDifference=null, firstChartDifference=null;
    for(let k=0;k<Math.min(t.length,wTris.length);k++){
        const saved=Array.from(F.triangleIndices.slice(k*3,k*3+3));
        const predicted=indices.slice(k*3,k*3+3);
        const sameIndex=predicted.every((p,i)=>p===saved[i]);
        indexTriples+=Number(sameIndex);
        if(!sameIndex&&firstIndexDifference===null)firstIndexDifference={triangle:k,predicted,saved};
        const sameChart=chartKey(t[k])===chartKey(wTris[k]);
        exactOrdered.push(sameChart);
        if(!sameChart&&firstChartDifference===null)firstChartDifference={triangle:k,predicted:t[k],saved:wTris[k]};
    }
    result.tests[label]={seedSlots:p.runs.length,strips:p.runs.filter(r=>r.length>0).length,
        chartCoverage:p.coverage,commonOrientedTriangles:t.filter(v=>wSet.has(cyclic(v))).length,
        exactOrderedChartTriangles:exactOrdered.filter(Boolean).length,matchingIndexTriples:indexTriples,
        exactRawIndexBuffer:indexTriples===wTris.length&&t.length===wTris.length,
        exactOrderedSignedPositions:positions.filter((v,k)=>k<observedXYZ.length&&bits(evaluate(v),observedXYZ[k])).length,
        firstChartDifference,firstIndexDifference};
}
result.normalParity='not tested independently of exact strip order';
console.log(JSON.stringify(result,null,2));
