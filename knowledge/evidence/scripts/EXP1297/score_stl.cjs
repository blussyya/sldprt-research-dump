'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const [root,evidence0,freeze]=process.argv.slice(2);
const evidence=path.resolve(evidence0);
const bytes=fs.readFileSync(freeze),frozen=JSON.parse(bytes);
const hash=b=>createHash('sha256').update(b).digest('hex');
const prov=JSON.parse(execFileSync('xz',['-dc',evidence+'/EXP1292/pair-results.json.xz']));
assert.equal(prov.frozenPairSha,frozen.provenanceSha);
const expected=new Map(prov.verifiedOutputs.map(r=>[r.part,r.hash]));
const key=a=>[...a].sort().join(':');
const dropZero=p=>{const b=Buffer.from(p,'hex');for(let i=0;i<12;i+=4)if(b.readUInt32LE(i)===0x80000000)b.writeUInt32LE(0,i);return b.toString('hex');};
const add=(m,k)=>{m[k]=(m[k]??0)+1;};
const lists=(m,k,v)=>{const t=m.get(k)??[];t.push(v);m.set(k,t);};
const OMIT=Array.from({length:4},(_,i)=>[0,1,2,3].filter(j=>i!==j));

function facetMaps(rows,normalZeroes) {
    const map=new Map(),vertices=new Set();
    let negativeZeroWords=0;
    for(const [i,raw] of rows.entries()){
        if(raw.some(x=>x!==dropZero(x))) {
            for(const x of raw){const w=Buffer.from(x,'hex');for(let j=0;j<12;j+=4)negativeZeroWords+=Number(w.readUInt32LE(j)===0x80000000);}
        }
        const p=normalZeroes?raw.map(dropZero):raw;
        p.forEach(x=>vertices.add(x));
        lists(map,key(p),i);
    }
    return {map,vertices,negativeZeroWords};
}

function triangleOwnership(rectangles,normalZeroes) {
    const map=new Map(), info=new Map();
    for(const r of rectangles){
        const p=normalZeroes?r.raw.map(dropZero):r.raw;
        const keys=OMIT.map(c=>key(c.map(j=>p[j])));
        assert.equal(new Set(keys).size,4);
        for(const k of keys)lists(map,k,r.id);
        info.set(r.id,{keys,p});
    }
    return {map,info};
}

function score(r,plane,contents) {
    const {keys,p}=plane.info.get(r.id);
    const actual=keys.map((k,i)=>({vertices:OMIT[i],facets:contents.map.get(k)??[],owners:plane.map.get(k).length})).filter(q=>q.facets.length);
    const allNativeCornersInMesh=p.filter(k=>contents.vertices.has(k)).length;
    const collect={cornersInMesh:allNativeCornersInMesh,matchedTriples:actual.length,
        matchedRecords:actual.reduce((n,a)=>n+a.facets.length,0),ambiguousTriples:actual.filter(a=>a.owners!==1).length};
    if(actual.some(q=>q.owners>1))return {...collect,state:'ambiguousNativeOwner'};
    if(actual.some(q=>q.facets.length>1))return {...collect,state:'duplicateFacetRecords'};
    if(actual.length!==2)return {...collect,state:actual.length>2?'tooManyCornerFacets':actual.length?'oneCornerFacet':'noCornerFacets'};
    const common=actual[0].vertices.filter(j=>actual[1].vertices.includes(j));
    const rising=common.every(i=>r.rising.includes(i));
    const falling=common.every(i=>r.falling.includes(i));
    if(rising===falling)return {...collect,state:'cornerPairDoesNotCoverRectangle'};
    const fin13=common.includes(1)&&common.includes(3);
    const orderedFacetOffsets=actual.map(q=>q.facets[0]).sort((a,b)=>a-b);
    return {...collect,state:'exactCornerPair',diagonal:rising?'rising':'falling',fin13,
        offsetParity:orderedFacetOffsets[1]===orderedFacetOffsets[0]+1?'adjacent':'apart'};
}

const sourceCounts={},translation={},bar={},perFile=[];
function tally(group,r,strict,zero,chosen) {
    group.source=(group.source??0)+1;
    add(group.strict??={},strict.state); add(group.zero??={},zero.state);
    add(group.strictCornerCount??={},strict.cornersInMesh);
    add(group.zeroCornerCount??={},zero.cornersInMesh);
    if(strict.state!=='exactCornerPair'&&zero.state==='exactCornerPair')group.zeroOnlyPair=(group.zeroOnlyPair??0)+1;
    if(chosen.state!=='exactCornerPair')return;
    group.matched=(group.matched??0)+1;
    add(group.actualDiagonal??={},chosen.diagonal);
    add(group.knownTemplate??={},chosen.fin13?'EXP1045NativeFIN13':'oppositeFIN02');
    add(group.recordSeparation??={},chosen.offsetParity);
    if(r.predicted!==null)add(group.sphereTransfer??={},r.predicted===chosen.diagonal?'agree':'contradict');
}
for(const f of frozen.all){
    assert.equal(expected.has(f.sha),true);
    for(const [k,v] of Object.entries(f.counts))sourceCounts[k]=(sourceCounts[k]??0)+v;
    const state=f.translation?.state??f.native;
    const e=translation[state]??={files:0,rectangles:0};
    e.files++;e.rectangles+=f.rectangles.length;
    if(state!=='sameUnshiftedAndPositiveSpace'||!f.rectangles.length)continue;
    const [scope,dir]=f.fixture;
    const raw=fs.readFileSync(path.join(root,scope,dir,'model.STL'));
    assert.equal(hash(raw),expected.get(f.sha));
    assert.equal(raw.length,f.stlBytes);
    const n=raw.readUInt32LE(80);
    assert.equal(84+50*n,raw.length);
    const facets=Array.from({length:n},(_,i)=>Array.from({length:3},(_,j)=>raw.subarray(96+50*i+12*j,108+50*i+12*j).toString('hex')));
    const strict=facetMaps(facets,false),zero=facetMaps(facets,true);
    const ns=triangleOwnership(f.rectangles,false),nz=triangleOwnership(f.rectangles,true);
    const specimen={sha:f.sha,id:`${scope.split('/').at(-1)}/${dir.split('_')[0]}`,
        stl:expected.get(f.sha),priorCompletePayload:f.priorCompletePayload,writer:f.writer,expected:f.predicted,
        negativeZeroStlVertexWords:strict.negativeZeroWords,
        faces:[]};
    for(const q of f.rectangles){
        const s=score(q,ns,strict),z=score(q,nz,zero);
        if(s.state==='exactCornerPair'&&z.state==='exactCornerPair')assert.equal(s.diagonal,z.diagonal);
        const chosen=s.state==='exactCornerPair'?s:z;
        const labels=['all',f.priorCompletePayload?'priorSixFacePayload':'outsidePriorSixFacePayload',
            `writer${f.writer}`,`writer${f.writer}-${f.priorCompletePayload?'prior':'outsidePrior'}`,q.role];
        labels.forEach(k=>tally(bar[k]??={},f,s,z,chosen));
        specimen.faces.push({id:q.id,chartClass:q.role,residualMetres:q.maxResidualMetres,strict:s,zero:z,
            chosenDiagonal:chosen.diagonal??null,nativeFIN13:chosen.fin13??null});
    }
    perFile.push(specimen);
}
const audit={sourceParts:frozen.all.length,comparedParts:perFile.length,
    outsidePriorComparedParts:perFile.filter(f=>!f.priorCompletePayload).length,
    sourceCounts,translation,bar,files:perFile};
console.log(JSON.stringify({nativeFreezeSha:hash(bytes),labelsSha:frozen.labelSha,provenanceSha:frozen.provenanceSha,audit},null,2));
