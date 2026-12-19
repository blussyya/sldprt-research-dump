'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const zlib=require('node:zlib'),{execFileSync}=require('node:child_process');
const {readerAt,digest}=require('./predict_cone_counts.cjs');
const [reader,evidence,source,checked,...roots]=process.argv.slice(2);
const api=readerAt(reader);
const get=n=>require(path.resolve(reader,'src',n));
const O=get('container/ole'),M=get('container/modern'),{edgePath}=get('brep/volume');
const p=JSON.parse(fs.readFileSync(source)),score=JSON.parse(fs.readFileSync(checked));
assert.equal(digest(fs.readFileSync(source)),score.nativePredictionSha);
const stateWant=new Map(),meta=new Map(p.files.map(x=>[x.sha,x]));
const stampMode=(a,b)=>a===null||b===null?'unreadable':a===b?'equal':a>b?'cacheBehind':'cacheAhead';
function state(raw,model,sha){
    const m=meta.get(sha),ole=M.isOLE2(raw)?O.read(raw):null;
    const list=ole?ole.entries:M.readDirectory(raw);
    const find=name=>list.find(e=>new RegExp('^(?:Contents/)?(?:_DL_VERSION_[0-9]+/)?'+name+'$').test(e.name));
    function read(e){
        if(!e)return null;
        if(ole)return Buffer.from(ole.stream(e));
        assert(e.size<=64*1024);
        const b=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),
            {maxOutputLength:Math.max(1,e.size)});
        assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
        return b;
    }
    const d=read(find('DLUpdateStamp')),s=read(find('ModelStamps'));
    const C=d?.length===6?d.readUInt32LE(0):null,D=s?.length===12?s.readUInt32LE(4):null;
    return {definition:m.header,root:m.root,saveCode:m.saveCode,writer:m.writer,
        configs:list.filter(e=>/(?:^|\/)Config-\d+-Partition$/.test(e.name)).length,
        bodyCount:new Set(model.faces.map(f=>f.body)).size,
        stamp:stampMode(D,C),versionRelation:m.writer===m.saveCode?'same':m.writer?'different':'unknown'};
}
const packs=['apex-fans.json.xz','two-ring-grids.json.xz'].map(n=>JSON.parse(execFileSync('xz',['-dc',path.join(evidence,'EXP958',n)],
    {maxBuffer:64*1024*1024})));
const qkey=(sha,face)=>sha+':'+face;
const witness=new Map(packs.flatMap(p=>p.cases).filter(q=>q.displayMatches.length===1)
    .map(q=>[qkey(q.file,q.face),q.displayMatches[0]]));
const requests=new Set();
for(const [group,stat] of Object.entries(score.scores))for(const q of stat.matchedRecords){
    if(!stateWant.has(q.sha))stateWant.set(q.sha,[]);
    stateWant.get(q.sha).push({group,q});requests.add(qkey(q.sha,q.face));
}
const results={};
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f)),sha=digest(raw);
    if(!stateWant.has(sha))continue;
    const {b,status}=api.extract(raw),arr=stateWant.get(sha);
    assert.equal(status,'cone');
    stateWant.delete(sha);
    const all=new Map(api.conesAndCylinders(b).map(x=>[x.f.id,x]));
    const spot=state(raw,b,sha);
    for(const {group,q} of arr){
        const x=all.get(q.face),display=witness.get(qkey(sha,q.face));
        assert(x&&display);
        const edgeEvidence=x.edges.map(k=>{
            const e=b.edges.get(k),w=edgePath(e,b.vertices);
            const stored=e.curve.type==='trimmed'?[e.curve.t0,e.curve.t1]:null;
            const rawPeriod=e.t0!==undefined&&e.t1!==undefined?Math.abs(e.t1-e.t0):null;
            const fin=e.pcurves.filter(t=>t.face===x.f.id).flatMap(t=>t.curve.type==='trimmed'?
                [Math.abs(t.curve.t1-t.curve.t0)]:[]);
            const delta=a=>Math.abs(a-2*Math.PI);
            return {nakedCircle:!e.v,topologicalClosure:!e.v||e.v[0]===e.v[1],
                pathErrorRadians:delta(Math.abs(w.t1-w.t0)),
                storedEdgeTrimErrorRadians:stored?delta(Math.abs(stored[1]-stored[0])):null,
                rawParameterErrorRadians:rawPeriod===null?null:delta(rawPeriod),
                finTrimErrorsRadians:fin.map(delta)};
        });
        const sum=x.rings.length===1?q.observed:2*q.observed;
        assert.equal(display.triangles,sum);
        assert.equal(display.rings.length,x.rings.length);
        const row={sha,face:q.face,mode:q.source.mode,definition:spot.definition,root:spot.root,
            saveCode:spot.saveCode,writer:spot.writer,configs:spot.configs,bodyCount:spot.bodyCount,
            stamp:spot.stamp,versionRelation:spot.versionRelation,
            analyticBody:q.source.trial.bodyRadial!==null,sharedComponentSize:q.source.component.length,
            observed:q.observed,sourceTrials:q.source.trial,
            sourceEdges:edgeEvidence,uniformSavedRingMaxErrorRadians:Math.max(...display.rings.map(r=>r.maxAngleError))};
        (results[group]??=[]).push(row);
    }
}
assert.equal(stateWant.size,0);
const totals={};
const mk=()=>({all:0,files:new Set(),checked:0,checkedFiles:new Set(),exact:0,over:0,under:0,
    exactFiles:new Set(),underFiles:new Set()});
function tally(table,k,r){
    const v=table[k]??=mk();
    const p=r.sourceTrials.bodyRadial;
    v.all++;v.files.add(r.sha);
    if(p!==null){
        v.checked++;v.checkedFiles.add(r.sha);
        if(p===r.observed){v.exact++;v.exactFiles.add(r.sha);}
        if(p>r.observed)v.over++;
        if(p<r.observed){v.under++;v.underFiles.add(r.sha);}
    }
}
const clarity=x=>Object.fromEntries(Object.entries(x).map(([k,v])=>[k,Object.fromEntries(
    Object.entries(v).map(([p,q])=>[p,q instanceof Set?q.size:q]))]));
for(const [name,arr] of Object.entries(results)){
    const byState={},byCombinedState={},byWord0={},byStamp={},byVersion={},byPhysical={},byConfig={};
    let fullFaces=0,fullEdges=0,explicit=0,explicitPartial=0,maxActualGapError=0,maxNativeGapError=0,
        unclosed=0,explicitFin=0,explicitFinPartial=0,boundedUnderAllFull=0;
    for(const x of arr.sort((a,b)=>a.sha.localeCompare(b.sha)||a.face-b.face)){
        const state=[x.mode,x.saveCode,x.writer,x.root,...x.definition];
        tally(byState,state.join(':'),x);
        tally(byCombinedState,[...state,x.stamp,x.configs,x.bodyCount,x.sharedComponentSize].join(':'),x);
        tally(byWord0,x.definition[0],x);
        tally(byStamp,x.stamp,x);
        tally(byVersion,x.versionRelation,x);
        tally(byPhysical,[x.bodyCount===1?'oneBody':'multipleBodies',x.sharedComponentSize===1?'oneFace':'shared'].join(':'),x);
        tally(byConfig,x.configs===1?'one':'multiple',x);
        maxActualGapError=Math.max(maxActualGapError,x.uniformSavedRingMaxErrorRadians);
        let complete=true;
        for(const e of x.sourceEdges){
            if(e.topologicalClosure&&e.pathErrorRadians<=1e-10)fullEdges++;
            else{complete=false;unclosed++;}
            maxNativeGapError=Math.max(maxNativeGapError,e.pathErrorRadians);
            for(const scalar of [e.storedEdgeTrimErrorRadians,e.rawParameterErrorRadians]){
                if(scalar===null)continue;
                explicit++;explicitPartial+=Number(scalar>1e-10);
                if(scalar>1e-10)complete=false;
            }
            for(const distance of e.finTrimErrorsRadians){
                explicitFin++;explicitFinPartial+=Number(distance>1e-10);
                if(distance>1e-10)complete=false;
            }
        }
        fullFaces+=Number(complete);
        boundedUnderAllFull+=Number(complete&&x.sourceTrials.bodyRadial!==null&&x.sourceTrials.bodyRadial<x.observed);
    }
    totals[name]={faces:arr.length,fullFaces,fullEdges,unclosed,explicit,explicitPartial,
        explicitFin,explicitFinPartial,boundedUnderAllFull,maxActualGapError,maxNativeGapError,
        byState:clarity(byState),byCombinedState:clarity(byCombinedState),byWord0:clarity(byWord0),byStamp:clarity(byStamp),
        byVersion:clarity(byVersion),byPhysical:clarity(byPhysical),byConfig:clarity(byConfig)};
}
function overlap(field){
    const a=totals.earlierBoundedNetBands[field],b=totals.heldoutNet[field];
    const groups=Object.keys(a).sort().filter(k=>a[k].exact>0&&b[k]?.under>0).map(k=>[k,a[k],b[k]]);
    const sum=(k,i)=>groups.reduce((n,r)=>n+r[i][k],0);
    return {bins:groups.length,earlierExact:sum('exact',1),heldoutChecked:sum('checked',2),
        heldoutExact:sum('exact',2),heldoutUnder:sum('under',2),groups};
}
const documented={
    nativePredictionSha:score.nativePredictionSha,scoredPrivateSha:digest(fs.readFileSync(checked)),
    principalOverlap:overlap('byState'),combinedStateOverlap:overlap('byCombinedState'),
    totals,
    scoredSummary:Object.fromEntries(Object.entries(score.scores).map(([n,row])=>{
        const {matchedRecords,contradictoryGroups,unmatched,...rest}=row;
        assert.equal(unmatched.length,0);
        return [n,{...rest,qualityAndGeometryCollisionGroups:contradictoryGroups.length}];
    })),
    local:score.localWitnesses.map(r=>({
        sha:r.sha,face:r.face,mode:r.mode,definition:r.definition,sourceTrials:r.sourcePredictions,
        display:r.display?{sectors:r.display.observed,triangles:r.display.triangles}:null,stlSha:r.stlSha,
        stl:r.stl.map(q=>({sectors:q.observed,triangles:q.triangles})),
    })),
    cases:results,
};
console.log(JSON.stringify(documented,null,2));
