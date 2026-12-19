'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');
const [, ,reader, file, uArg, vArg, option]=process.argv;
const legacy=path.resolve(process.env.LEGACY_EVIDENCE??path.join(__dirname,'../order'));
const fileOf=name=>path.join(legacy,name);
const {loadReader,reconstruct,indicesOf}=require(fileOf('native_sphere_core.cjs'));
const {seeds}=require(fileOf('legacy_schedule.cjs'));
const D=require(path.resolve(reader,'src/display'));
const U=Number(uArg),V=Number(vArg);
assert(U>0 && V>=12 && (U===2*V-1||U===2*V));
const mod=(a,n)=>(a%n+n)%n;
const hash=b=>createHash('sha256').update(b).digest('hex');
const id=p=>p.join(':');
const TAU=2*Math.PI;
const norm=t=>[0,1,2].map(k=>t.slice(k).concat(t.slice(0,k)).map(id).join('|')).sort()[0];
const legacySource=fs.readFileSync(fileOf('legacy_schedule.cjs'),'utf8');
assert.equal(hash(legacySource),'c0a24fefb70b172e1b7d586fe5e9d0c83c212c0334af542e3705db8a6e85a592');
assert.equal(legacySource.split('U===2*V &&').length,2);
const source=legacySource.replace('U===2*V &&','U===2*V-1 &&');
const exportsAtOdd={exports:{}};
new Function('require','module',source)(require,exportsAtOdd);
const oddSeeds=U===2*V-1?exportsAtOdd.exports.seeds(U,V):seeds(U,V);

function arrayHash(xs, writer){
    const b=Buffer.alloc(4*xs.length);
    xs.forEach((x,i)=>b[writer](x,4*i));
    return hash(b);
}

const raw=fs.readFileSync(file),api=loadReader(reader),{G,evaluator}=api;
const {S,schema,partition}=api.sphere(raw);
const direct=([i,j])=>{
    const Y=G.cross(S.a,S.x);
    const a=Math.max(i,0)*(TAU/U), b=-Math.PI/2+j*(Math.PI/V), r=S.r*Math.cos(b), z=S.r*Math.sin(b);
    return S.c.map((p,k)=>Math.fround(p+(S.x[k]*Math.cos(a)+Y[k]*Math.sin(a))*r+S.a[k]*z));
};
const nativeEval=evaluator(S,U,V);
const variants={
    exactOddSubstitution:reconstruct(oddSeeds,U,V),
    exactOddFallingDiagonal:reconstruct(oddSeeds,U,V,false),
    wrappedEvenSeeds:reconstruct(seeds(2*V,V).map(t=>t.map(([i,j])=>[i===-1?i:mod(i,U),j])),U,V),
    straightMeridians:reconstruct(Array.from({length:U},(_,i)=>[[-1,0],[mod(i+1,U),1],[i,1]]),U,V),
};
const supportedByLegacy=(()=>{try {seeds(U,V);return true;} catch(e){assert.equal(e.code,'ERR_ASSERTION');return false;}})();
const chartPointCount=U*(V-1)+2,chartTriangleCount=2*U*(V-1);
const chartPoints=[[-1,0],[-1,V]];
for(let i=0;i<U;i++)for(let j=1;j<V;j++)chartPoints.push([i,j]);
const positionModels={legacyRecurrence:new Map(chartPoints.map(p=>[id(p),nativeEval(p)])),
    directAngles:new Map(chartPoints.map(p=>[id(p),direct(p)]))};

const {faces}=D.parseSLDPRT(raw,Z.inflateRawSync,Z.inflateSync);
assert.equal(faces.length,1);
const [F]=faces,Y=G.cross(S.a,S.x),wanted=[];
let residual=0;
for(let k=0;k<F.vertexCount;k++){
    const p=Array.from(F.vertices.slice(3*k,3*k+3)), r=G.sub(p,S.c);
    const x=G.dot(r,S.x),y=G.dot(r,Y),z=G.dot(r,S.a);
    const a=Math.atan2(y,x),b=Math.atan2(z,Math.hypot(x,y));
    const i=Math.round(a*U/TAU), j=Math.round((b+Math.PI/2)*V/Math.PI);
    residual=Math.max(residual,Math.abs(b-(-Math.PI/2+j*Math.PI/V)));
    if(j>0&&j<V)residual=Math.max(residual,Math.abs(a-i*TAU/U));
    wanted.push([j===0||j===V?-1:mod(i,U),j]);
}
assert(residual<1e-5);
let offset=0;
const wantedRuns=F.stripLengths.map(n=>{
    const r=wanted.slice(offset,offset+n);offset+=n;return r;
});
assert.equal(offset,wanted.length);
const wantedSeeds=wantedRuns.map(r=>r.slice(0,3));
const runKey=r=>r.map(id).join('|');
const bitEqual=(a,b)=>a.every((v,i)=>Object.is(v,b[i]));
const coordinateEqual=(a,b)=>a.every((v,i)=>v===b[i]);
function comparePositions(predict){
    let exactBits=0, coordinatesIgnoringZeroSign=0, maxMetres=0;
    const unique=new Set(),wrongAddress=new Set(),wrongCoordinates=new Set(),mismatchRows={};
    for(let k=0;k<wanted.length;k++){
        const p=wanted[k], key=id(p), expected=predict.get(key), actual=Array.from(F.vertices.slice(3*k,3*k+3));
        unique.add(key);
        exactBits+=Number(bitEqual(expected,actual));
        coordinatesIgnoringZeroSign+=Number(coordinateEqual(expected,actual));
        if(!bitEqual(expected,actual)){
            wrongAddress.add(key);
            mismatchRows[p[1]]=(mismatchRows[p[1]]??0)+1;
        }
        if(!coordinateEqual(expected,actual))wrongCoordinates.add(key);
        maxMetres=Math.max(maxMetres,Math.hypot(...G.sub(expected,actual)));
    }
    return {exactBits,coordinatesIgnoringZeroSign,uniqueExactBits:unique.size-wrongAddress.size,
        uniqueIgnoringZeroSign:unique.size-wrongCoordinates.size,maxMetres,mismatchRows};
}
const wTris=[];
for(let k=0;k<F.triangleIndices.length;k+=3)wTris.push(Array.from(F.triangleIndices.slice(k,k+3),i=>wanted[i]));
const observedPositions=Array.from({length:F.vertexCount},(_,k)=>Array.from(F.vertices.slice(3*k,3*k+3)));
const wSet=new Set(wTris.map(norm)),wRunSet=new Set(wantedRuns.map(runKey)),wSeedSet=new Set(wantedSeeds.map(runKey));
const diagnostics=Object.fromEntries(Object.entries(variants).map(([name,model])=>{
    const points=model.runs.flat(),indices=indicesOf(model.runs),t=[];
    for(let k=0;k<indices.length;k+=3)t.push(indices.slice(k,k+3).map(i=>points[i]));
    const pSet=new Set(t.map(norm)), seedSet=new Set(model.runs.filter(r=>r.length).map(r=>runKey(r.slice(0,3))));
    return [name,{runs:model.runs.length,nonempty:model.runs.filter(r=>r.length).length,
        triangles:model.coverage,vertices:points.length,
        commonOrientedTriangles:[...pSet].filter(x=>wSet.has(x)).length,
        commonCompleteStrips:model.runs.filter(r=>wRunSet.has(runKey(r))).length,
        commonEmittedSeeds:[...seedSet].filter(r=>wSeedSet.has(r)).length,
        exactStripLengthSlots:model.runs.filter((r,k)=>r.length===wantedRuns[k]?.length).length,
        exactStripAddressSlots:model.runs.filter((r,k)=>runKey(r)===runKey(wantedRuns[k]??[])).length,
        equalAddressSlots:points.filter((p,k)=>id(p)===id(wanted[k]??[])).length,
        exactOrderedPositionRecords:points.filter((p,k)=>k<wanted.length&&
            bitEqual(positionModels.legacyRecurrence.get(id(p)),observedPositions[k])).length,
        equalIndexTriples:t.filter((_,k)=>indices.slice(3*k,3*k+3)
            .every((p,i)=>p===F.triangleIndices[3*k+i])).length,
        exactOrderedChartTriples:t.filter((p,k)=>runKey(p)===runKey(wTris[k]??[])).length}];
}));
const witnessReplay=reconstruct(wantedSeeds,U,V);
assert(wSet.size===chartTriangleCount);
const strands=Object.fromEntries([false,true].map(rising=>{
    const generated=reconstruct(wantedSeeds,U,V,rising);
    return [rising?'rising':'falling',{coverage:generated.coverage,matchingRuns:
        generated.runs.filter((r,k)=>runKey(r)===runKey(wantedRuns[k])).length}];
}));
function growthAudit(runs){
    const chart=new Map(),edges=new Map(),idx=(i,j)=>[j===0||j===V?-1:mod(i,U),j];
    const key=vs=>vs.map(id).sort().join('|');
    function add(t){
        const name=key(t);
        assert(!chart.has(name));chart.set(name,t);
        for(let k=0;k<3;k++){
            const edge=key([t[k],t[(k+1)%3]]);
            if(!edges.has(edge))edges.set(edge,[]);
            edges.get(edge).push(name);
        }
    }
    for(let i=0;i<U;i++){
        add([idx(i,0),idx(i,1),idx(i+1,1)]);
        for(let j=1;j<V-1;j++){
            add([idx(i,j),idx(i+1,j),idx(i+1,j+1)]);
            add([idx(i,j),idx(i+1,j+1),idx(i,j+1)]);
        }
        add([idx(i,V),idx(i,V-1),idx(i+1,V-1)]);
    }
    assert.equal(chart.size,chartTriangleCount);
    assert([...edges.values()].every(x=>x.length===2));
    const atPole=p=>p[0]<0;
    const stop=(r,policy)=>['either','northLeadingCap'].includes(policy)&&(atPole(r[1])||atPole(r.at(-1)))||
        policy==='northLeadingCap'&&r.length===3&&r[0][0]===-1&&r[0][1]===V||
        policy==='eitherLeadingCap'&&(atPole(r[1])||atPole(r.at(-1))||r.length===3&&atPole(r[0]))||
        policy==='last'&&atPole(r.at(-1))||policy==='middle'&&atPole(r[1]);
    function take(t,used,blocked){
        const end=t.slice(-2), next=edges.get(key(end)).find(x=>!used.has(x)&&!blocked.has(x));
        if(next===undefined)return null;
        return {name:next,point:chart.get(next).find(a=>end.every(b=>id(a)!==id(b)))};
    }
    const measuredSeeds=runs.map(r=>key(r.slice(0,3))),base=runs.map((_,i)=>i);
    assert.equal(new Set(measuredSeeds).size,measuredSeeds.length);
    const metrics={},empty=new Set();
    const traces={};
    for(const reversed of [true,false]){
        const indices=reversed?base.slice().reverse():base;
        const direction=reversed?'reverse':'forward';
        const used=new Set(),counts={},
            tally=k=>counts[k]=(counts[k]??0)+1, examples={};
        for(const i of indices){
            const measured=runs[i],r=measured.slice(0,3),name=key(r);
            assert(!used.has(name));
            used.add(name);
            for(let k=3;k<measured.length;k++){
                const next=take(r,used,empty);
                assert(next&&id(next.point)===id(measured[k]));
                if(stop(r,'either')){
                    tally('continuedAcrossLegacyPoleStop');
                    examples.continuedAcrossLegacyPoleStop??={index:i,length:measured.length,
                        step:k,edge:r.slice(-2),next:next.point};
                }
                r.push(next.point);
                used.add(next.name);
            }
            const next=take(r,used,empty);
            if(next&&!stop(r,'either')){
                tally('stoppedBeforeUnusedAdjacentTriangle');
                examples.stoppedBeforeUnusedAdjacentTriangle??={index:i,length:measured.length,
                    edge:r.slice(-2),next:next.point,nextSeedIndex:measuredSeeds.indexOf(next.name)};
            }else if(next){
                tally('stoppedAtPoleWithUnusedAdjacentTriangle');
            }else{
                tally('stoppedExhaustedAdjacentTriangle');
            }
        }
        traces[direction]={counts,examples};
        for(const policy of ['either','last','middle','never','northLeadingCap','eitherLeadingCap'])for(const reserve of [false,true]){
            const seen=new Set(),reserved=new Set(measuredSeeds),pred=[];
            for(const i of indices){
                const r=runs[i].slice(0,3),name=key(r);
                reserved.delete(name);
                if(seen.has(name)){pred[i]=[];continue;}
                seen.add(name);
                for(;!stop(r,policy);){
                    const next=take(r,seen,reserve?reserved:empty);
                    if(!next)break;
                    r.push(next.point);seen.add(next.name);
                }
                pred[i]=r;
            }
            const addresses=pred.flat(), indexBuffer=indicesOf(pred);
            const exactPositions=addresses.filter((p,k)=>k<wanted.length&&
                bitEqual(positionModels.legacyRecurrence.get(id(p)),observedPositions[k])).length;
            metrics[[direction,policy,reserve?'reserve':'plain'].join('-')]={coverage:seen.size,
                exactlyReplayedStrips:pred.filter((r,k)=>runKey(r)===runKey(runs[k])).length,
                exactOrderedAddressSlots:addresses.filter((p,k)=>id(p)===id(wanted[k]??[])).length,
                exactOrderedPositionRecords:exactPositions,
                exactIndexBuffer:indexBuffer.length===F.triangleIndices.length&&indexBuffer.every((p,k)=>p===F.triangleIndices[k]),
                indexHash:arrayHash(indexBuffer,'writeUInt32LE'),
                positionHash:arrayHash(addresses.flatMap(p=>positionModels.legacyRecurrence.get(id(p))),'writeFloatLE')};
        }
    }
    return {metrics,traces};
}
const doc={sha:hash(raw),partition,schema,grid:[U,V],
    nativeGeometry:{centreMetres:S.c,radiusMetres:S.r,axis:S.a,basisX:S.x,sense:S.sense},
    reference:{maxAddressErrorRadians:residual,triangles:wTris.length,positions:F.vertexCount,
        uniqueChartAddresses:new Set(wanted.map(id)).size,strips:wantedRuns.length,
        indexHash:arrayHash(Array.from(F.triangleIndices),'writeUInt32LE'),
        positionHash:arrayHash(Array.from(F.vertices),'writeFloatLE')},
    expected:{chartPointCount,chartTriangleCount},supportedByLegacy,diagnostics,
    candidateSeedOverlap:oddSeeds.filter(x=>wSeedSet.has(runKey(x))).length,
    cachedSeedGrowth:growthAudit(wantedRuns),
    nativePositionArithmetic:Object.fromEntries(Object.entries(positionModels).map(([k,v])=>[k,comparePositions(v)])),
    replayWithCacheSeeds:{provided:wantedSeeds.length,strands,exactAddressSlots:witnessReplay.runs.flat()
        .filter((p,i)=>id(p)===id(wanted[i]??[])).length}};
if(option==='--trace'){
    doc.trace={measured:wantedRuns.map(r=>[r.length,...r.slice(0,3),...r.slice(-2)]),
        predicted:variants.exactOddSubstitution.runs.map(r=>[r.length,...r.slice(0,3),...r.slice(-2)])};
}
console.log(JSON.stringify(doc,null,2));
