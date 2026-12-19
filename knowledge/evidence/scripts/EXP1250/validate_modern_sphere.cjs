'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const Z = require('node:zlib');
const {createHash} = require('node:crypto');
const [reader, uArg, vArg, ...files] = process.argv.slice(2);
const {loadReader,reconstruct,indicesOf,predict} = require('./modern_sphere_core.cjs');
const D = require(path.resolve(reader, 'src/display'));
const api=loadReader(reader), {G,evaluator}=api;
const TAU = 2 * Math.PI;
const mod = (a, n) => (a % n + n) % n;
const pole = v => v[0] < 0;
const ident = v => v.join(':');
const unordered = vs => vs.map(ident).sort().join('|');
const bits = (a,b) => a.every((v,i) => Object.is(v,b[i]));
const noZeroSign = (a,b) => a.every((v,i) => v===b[i]);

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

function check(model, saved, face, S, U, V) {
    const positions=model.runs.flat(), evaluate=evaluator(S,U,V);
    const xyz=positions.map(evaluate), triangles=indicesOf(model.runs);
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

const {seeds}=require('./modern_schedule.cjs');
const U=Number(uArg), V=Number(vArg), schedule=seeds(U,V);
const model=reconstruct(schedule,U,V,false);
const rotate=n=>schedule.map(s=>s.map(([u,v])=>[u<0?u:mod(u+n,U),v]));
const mirror=schedule.map(s=>s.map(([u,v])=>[u<0?u:mod(-u,U),V-v]));
const variants={
    fittedModernFronts:model,
    oneSectorShift:reconstruct(rotate(1),U,V,false),
    halfTurn:reconstruct(rotate(U/2),U,V,false),
    pairedMirror:reconstruct(mirror,U,V,false),
    emittedCycle:{runs:model.runs.slice(1).concat(model.runs.slice(0,1)),coverage:model.coverage},
    wrongDiagonal:reconstruct(schedule,U,V,true),
    straightMeridians:reconstruct(Array.from({length:U},(_,u)=>[[-1,0],[mod(u+1,U),1],[u,1]]),U,V,false)
};
assert.equal(model.coverage,2*U*(V-1));

function rotations(n, origin, step) {
    const dc=Math.cos(step), ds=Math.sin(step);
    let c=Math.cos(origin), s=Math.sin(origin);
    return Array.from({length:n},()=> {
        const pair=[c,s];
        [c,s]=[c*dc-s*ds,s*dc+c*ds];
        return pair;
    });
}

function normals(S,F,pred,U,V) {
    const axes=rotations(U+1,0,TAU/U), A=rotations(V+1,Math.PI,-S.sense*Math.PI/V);
    const Y=G.cross(S.a,S.x);
    let theta=0;
    const step=TAU/U;
    const polarAngles=Array.from({length:U+1},(_,i)=>{
        const t=i===U?TAU:theta;
        theta+=step;
        return t;
    });
    const pos=pred.runs.flat();
    const result={records:F.vertexCount,comparable:Math.min(pos.length,F.vertexCount),
        chartBitsExact:0,chartIgnoringZeroSign:0,chartMaxAbs:0,radialNormalizedBitsExact:0,
        radialNormalizedMaxAbs:0,chartMismatchAtPoles:0, poleAware:{wrapped:{exact:0,ignoringZeroSign:0},
        unwrapped:{exact:0,ignoringZeroSign:0},positiveZeros:{exact:0,ignoringZeroSign:0},
        scalarAtPole:{exact:0,ignoringZeroSign:0}, scalarEverywhere:{exact:0,ignoringZeroSign:0},
        wrongPoleEnd:{exact:0,ignoringZeroSign:0}}, poleAddresses:0,poleAddressMatches:0,
        poleMaxAzimuthErrorSectors:0,lateFailures:[]};
    const evalP=evaluator(S,U,V);
    let h=0;
    for(const run of pred.runs) for(let index=0;index<run.length;index++,h++){
        const [i,j]=run[index], cv=Math.cos(-Math.PI/2+j*(Math.PI/V));
        function normalAt(u,scalar=false) {
            const [ct,st]=scalar?[Math.cos(polarAngles[u]),Math.sin(polarAngles[u])]:axes[u];
            return S.a.map((a,k)=>Math.fround((S.x[k]*ct+Y[k]*st)*cv+a*A[j][0]));
        }
        let address=Math.max(i,0), opposite=address;
        const analytic=normalAt(address);
        if(i<0){
            const local=index===0?run.slice(1,3):index===run.length-1?run.slice(-3,-1):[run[index-1],run[index+1]];
            const [a,b]=local.map(v=>v[0]);
            assert(a>=0&&b>=0);
            const low=mod(b-a,U)===1?a:b;
            assert(mod(low+1,U)===(low===a?b:a));
            address=j===V?low+1:low;
            opposite=j===V?low:low+1;
        }
        const variants={wrapped:normalAt(mod(address,U)),unwrapped:normalAt(address),
            positiveZeros:normalAt(address).map(x=>x===0?0:x),
            scalarAtPole:normalAt(address,i<0).map(x=>x===0?0:x),
            scalarEverywhere:normalAt(address,true).map(x=>x===0?0:x),
            wrongPoleEnd:normalAt(opposite).map(x=>x===0?0:x)};
        const radial=G.unit(G.sub(evalP([i,j]),S.c)).map(Math.fround);
        const wanted=Array.from(F.normals.slice(3*h,3*h+3));
        assert.equal(wanted.length,3);
        if(i<0){
            const az=Math.atan2(G.dot(wanted,Y),G.dot(wanted,S.x))*U/TAU;
            result.poleAddresses++;
            result.poleAddressMatches+=Number(mod(Math.round(az),U)===mod(address,U));
            result.poleMaxAzimuthErrorSectors=Math.max(result.poleMaxAzimuthErrorSectors,Math.abs(az-Math.round(az)));
        }
        result.chartBitsExact+=Number(bits(analytic,wanted));
        result.chartIgnoringZeroSign+=Number(noZeroSign(analytic,wanted));
        result.chartMaxAbs=Math.max(result.chartMaxAbs,...analytic.map((n,k)=>Math.abs(n-wanted[k])));
        result.radialNormalizedBitsExact+=Number(bits(radial,wanted));
        result.radialNormalizedMaxAbs=Math.max(result.radialNormalizedMaxAbs,...radial.map((n,k)=>Math.abs(n-wanted[k])));
        result.chartMismatchAtPoles+=Number(i<0&&!bits(analytic,wanted));
        for(const [name,normal] of Object.entries(variants)){
            const total=result.poleAware[name];
            total.exact+=Number(bits(normal,wanted));
            total.ignoringZeroSign+=Number(noZeroSign(normal,wanted));
        }
        if(!bits(variants.scalarAtPole,wanted)){
            const f32=a=>Array.from(new Uint32Array(new Float32Array(a).buffer),v=>v.toString(16).padStart(8,'0'));
            result.lateFailures.push({i,j,address,slot:h,predicted:f32(variants.scalarAtPole),wanted:f32(wanted)});
        }
    }
    result.maximumPoleAwareError=Math.max(0,...result.lateFailures.flatMap(r=>{
        const f32=h=>Buffer.from(h.match(/../g).reverse().join(''),'hex').readFloatLE(0);
        return r.predicted.map((v,k)=>Math.abs(f32(v)-f32(r.wanted[k])));
    }));
    return result;
}

function setWithWinding(runs,saved,face){
    const tuple=(vs)=>vs.map(ident);
    const cyc=(vs)=>{
        const x=tuple(vs);
        return [0,1,2].map(i=>x.slice(i).concat(x.slice(0,i)).join('|')).sort()[0];
    };
    const P=new Set(),Q=new Set();
    for(const run of runs)
        for(let j=0;j+2<run.length;j++){
            const p=j%2;
            P.add(cyc([run[j+p],run[j+1-p],run[j+2]]));
        }
    for(let j=0;j+2<face.triangleIndices.length;j+=3){
        const x=Array.from(face.triangleIndices.slice(j,j+3),i=>saved.addr[i]);
        Q.add(cyc(x));
    }
    return [...P].filter(k=>Q.has(k)).length;
}

const out=[];
for(const file of files){
    const raw=fs.readFileSync(file);
    const {S,schema,points,indices}=predict(raw,U,V,api);
    // Every address and its position are present before the cache is opened.
    const mesh=Object.fromEntries(Object.entries(variants).map(([name,pred])=>
        [name,pred.runs.flat().map(evaluator(S,U,V))]));
    const {faces}=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
    assert.equal(faces.length,1);
    const [face]=faces, saved=decodeSaved(S,face,U,V);
    assert(saved.residual<1e-5);
    const hash=(values,writer)=> {
        const bytes=Buffer.alloc(4*values.length);
        for(let i=0;i<values.length;i++) bytes[writer](values[i],i*4);
        return createHash('sha256').update(bytes).digest('hex');
    };
    const byteChecks={
        predictedPositions:hash(points.flat(),'writeFloatLE'),
        observedPositions:hash(face.vertices,'writeFloatLE'),
        predictedIndices:hash(indices,'writeUInt32LE'),
        observedIndices:hash(face.triangleIndices,'writeUInt32LE')};

    const checks=Object.fromEntries(Object.entries(variants).map(([name,pred])=>{
        assert.equal(mesh[name].length,pred.runs.reduce((n,s)=>n+s.length,0));
        return [name,{...check(pred,saved,face,S,U,V),orientedTriangleSet:setWithWinding(pred.runs,saved,face)}];
    }));
    out.push({sha:createHash('sha256').update(raw).digest('hex'),schema,
        sphere:{r:S.r,axis:S.a,x:S.x,sense:S.sense},
        reference:{vertices:face.vertexCount,strips:face.stripLengths.length,triangles:face.triangleIndices.length/3,
            maxAddressErrorRad:saved.residual}, byteChecks, checks,
        normals:checks.fittedModernFronts.exactOrderedTriangles===face.triangleIndices.length/3?
            normals(S,face,model,U,V):null});
}

const synthetic=[];
for(const v of [16,17,18,20,24,27,30,31,32,33,34,35,36,37,40,48,50,64,77,90]){
    const s=seeds(2*v,v), p=reconstruct(s,2*v,v,false);
    const data={grid:[2*v,v],strips:p.runs.length,nonempty:p.runs.filter(r=>r.length>=3).length,
        covered:p.coverage,expected:4*v*(v-1)};
    assert(data.covered===data.expected&&data.strips===data.nonempty);
    synthetic.push(data);
}
console.log(JSON.stringify({grid:[U,V],seedDigest:createHash('sha256').update(JSON.stringify(schedule)).digest('hex'),
    independentFiles:out,syntheticCoverage:synthetic},null,2));
