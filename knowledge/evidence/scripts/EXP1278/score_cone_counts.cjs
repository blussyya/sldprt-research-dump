'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const zlib=require('node:zlib'),{execFileSync}=require('node:child_process');
const {readerAt,digest}=require('./predict_cone_counts.cjs');
const [reader,evidence,predictions,...localFiles]=process.argv.slice(2);
const api=readerAt(reader),{G}=api;
const D=require(path.resolve(reader,'src/display'));
const native=JSON.parse(fs.readFileSync(predictions));
const joined=new Map(native.files.map(x=>[x.sha,{meta:x,faces:new Map(x.faces.map(q=>[q.face,q]))}]));
const folder=(n,f)=>path.join(evidence,n,f);
const packed=(n,f)=>JSON.parse(execFileSync('xz',['-dc',folder(n,f)],{maxBuffer:64*1024*1024}));
const old=packed('EXP960','native-envelopes.json.xz');
const oldHashes=new Set(old.map(r=>r.file));
const key=row=>[row.sha,row.face].join(':');
const eps=1e-10;
function eq(a,b){return Math.abs(a-b)<=eps;}
const getRaw=f=>fs.readFileSync(f);
function readObservation(q){
    if(q.displayMatches.length!==1)return null;
    const {rings}=q.displayMatches[0];
    assert(rings.length===q.boundaryRings&&rings.every(t=>t.sectors===rings[0].sectors));
    return {sha:q.file,face:q.face,saveCode:q.code,mode:q.boundaryRings===1?'apex':'band',
        nativeHalfAngle:q.halfAngle,observed:rings[0].sectors,radii:rings.map(r=>r.radius)};
}
const all=[...packed('EXP958','apex-fans.json.xz').cases,...packed('EXP958','two-ring-grids.json.xz').cases]
    .map(readObservation).filter(Boolean);
assert.equal(all.length,1256);
const observations=new Map(all.map(q=>[key(q),q]));
assert.equal(observations.size,all.length);

const geometryTestSource=fs.readFileSync(folder('EXP958','check_cone_grids.cjs'),'utf8');
const funAt=geometryTestSource.indexOf('function test(f,sf,C){');
const endAt=geometryTestSource.indexOf('\nfor(const leaf',funAt);
assert(funAt>0&&endAt>funAt);
const geometryTest=new Function('G','TAU',geometryTestSource.slice(funAt,endAt)+'\nreturn test;')(G,2*Math.PI);
function candidateFromStl(b,x,shift){
    const n=b.readUInt32LE(80),support=1e-6,levelTol=1e-7;
    assert.equal(b.length,84+50*n);
    const height=x.rings.map(c=>G.dot(G.sub(c.c,x.s.p),x.s.a));
    const apexHeight=x.apex?G.dot(G.sub(x.apex,x.s.p),x.s.a):null;
    const verts=[],tr=[];
    for(let i=0;i<n;i++){
        const xyz=Array.from({length:3},(_,j)=>shift.map((o,k)=>b.readFloatLE(96+50*i+12*j+4*k)/1000-o));
        const which=xyz.map(q=>{
            const rel=G.sub(q,x.s.p),h=G.dot(rel,x.s.a);
            const rho=G.norm(G.sub(rel,G.mul(x.s.a,h)));
            if(Math.abs(rho-Math.abs(x.s.r+h*x.k))>support)return -1;
            const found=height.findIndex((z,j)=>Math.abs(z-h)<levelTol&&Math.abs(rho-x.rings[j].r)<support);
            if(found>=0)return found;
            return apexHeight!==null&&Math.abs(apexHeight-h)<levelTol&&rho<levelTol?1:-1;
        });
        if(which.includes(-1)||new Set(which).size!==2)continue;
        const p=verts.length/3;
        for(const v of xyz)verts.push(...v);
        tr.push(p,p+1,p+2);
    }
    if(!tr.length)return null;
    return geometryTest(x.s,{vertices:verts,triangleIndices:tr},x.rings);
}
const localWitnesses=[];
for(const name of localFiles){
    const raw=getRaw(name),sha=digest(raw),found=joined.get(sha),part=api.extract(raw);
    assert(found&&part.status==='cone');
    const display=D.parseSLDPRT(raw,zlib.inflateRawSync,zlib.inflateSync).faces;
    const stl=getRaw(path.join(path.dirname(name),'model.STL'));
    for(const x of api.conesAndCylinders(part.b).filter(x=>x.s.type==='cone')){
        const observation=display.map(f=>geometryTest(x.s,f,x.rings)).filter(Boolean);
        const set=[];const noShift=[0,0,0],offset=x.box.map(q=>Math.max(0,-q[0]));
        for(const [mode,p] of [['sameOrigin',noShift],['positiveBox',offset]]){
            if(set.length&&p.every(q=>!q))continue;
            const s=candidateFromStl(stl,x,p);
            if(s)set.push({mode,observed:s.rings[0].sectors,triangles:s.triangles,supportErrorMetres:s.maxSupportError});
        }
        const row=found.faces.get(x.f.id);
        assert(row);
        localWitnesses.push({sha,face:x.f.id,definition:found.meta.header,mode:row.mode,
            radiusMetres:Math.max(...row.trimRadiiMetres),halfAngleRadians:row.halfAngleRadians,
            sourcePredictions:row.trial,display:observation.length===1?{observed:observation[0].rings[0].sectors,
                triangles:observation[0].triangles,supportErrorMetres:observation[0].maxSupportError}:null,
            displayMatches:observation.length,stlSha:digest(stl),stl:set});
    }
}
const localSet=new Set(localWitnesses.map(r=>r.sha));
const oldGroup=old.filter(r=>r.box.bounded).map(r=>{
    const row=observations.get([r.file,r.face].join(':'));
    assert(row&&row.observed===r.sectors);
    return {...row,earlierDiagonalMetres:r.box.diagonal};
});
assert.equal(oldGroup.length,46);
const held=all.filter(v=>!oldHashes.has(v.sha)&&!localSet.has(v.sha));
const collision=(x,y)=>Math.round(x/y);
const scores={};
function score(label,dataset){
    const unmatched=[],compared=[];
    for(const q of dataset){
        const f=joined.get(q.sha),r=f?.faces.get(q.face);
        if(!r){unmatched.push({...q,reason:f?'face could not be checked in the selected native partition':'file had no usable cone record'});continue;}
        assert.equal(f.meta.saveCode,q.saveCode);
        assert.equal(r.mode,q.mode);
        assert(eq(q.nativeHalfAngle,r.halfAngleRadians)&&q.radii.every((v,j)=>eq(v,r.trimRadiiMetres[j])));
        compared.push({obs:q,source:r,meta:f.meta});
    }
    const summary={},byMode={},byCount={},signatures=new Map();
    const common=compared.filter(x=>x.source.trial.bodyRadial!==null&&x.source.trial.faceRadial!==null);
    const mk=()=>({checked:0,exact:0,under:0,over:0,unavailable:0,byFile:new Map()});
    function add(m,name,ob,p){
        const o=(m[name]??=mk());
        if(p===null){o.unavailable++;return;}
        o.checked++;
        o.exact+=Number(p===ob.observed);o.under+=Number(p<ob.observed);o.over+=Number(p>ob.observed);
        o.byFile.set(ob.sha,(o.byFile.get(ob.sha)??true)&&p===ob.observed);
    }
    const tally=(stat)=>Object.fromEntries(Object.entries(stat).map(([n,q])=>{
        const {byFile,...rest}=q;
        return [n,{...rest,files:byFile.size,allCheckedFacesExactFiles:[...byFile.values()].filter(Boolean).length}];
    }));
    for(const x of compared){
        for(const [variant,p] of Object.entries(x.source.trial)){
            add(summary,variant,x.obs,p);
            add(byMode[x.obs.mode]??={},variant,x.obs,p);
            const set=x.obs.observed<24?'below24':x.obs.observed===24?'exactly24':'above24';
            add(byCount[set]??={},variant,x.obs,p);
        }
        const r=x.source,m=x.meta;
        if(r.bodyBoxLengthsMetres){
            const sig=[
                m.writer,m.saveCode,...m.header,r.mode,
                collision(Math.abs(r.halfAngleRadians),1e-10),
                ...r.trimRadiiMetres.map(x=>collision(x,1e-9)).sort((a,b)=>a-b),
                ...r.faceBoxLengthsMetres.map(x=>collision(x,1e-9)).sort((a,b)=>a-b),
                ...r.bodyBoxLengthsMetres.map(x=>collision(x,1e-9)).sort((a,b)=>a-b),
            ].join(':');
            if(!signatures.has(sig))signatures.set(sig,[]);
            signatures.get(sig).push(x);
        }
    }
    const commonSummary={};
    for(const x of common)for(const [name,p] of Object.entries(x.source.trial))add(commonSummary,name,x.obs,p);
    const contradictoryGroups=[...signatures.values()].filter(group=>{
        const counts=new Set(group.map(x=>x.obs.observed));
        return counts.size>1&&new Set(group.map(x=>x.obs.sha)).size>1;
    }).map(group=>group.map(x=>({sha:x.obs.sha,face:x.obs.face,observed:x.obs.observed,
        header:x.meta.header,halfAngleRadians:x.source.halfAngleRadians,trimRadiiMetres:x.source.trimRadiiMetres,
        sourceTrials:x.source.trial})));
    scores[label]={witnesses:dataset.length,witnessFiles:new Set(dataset.map(x=>x.sha)).size,
        matched:compared.length,matchedFiles:new Set(compared.map(x=>x.obs.sha)).size,
        commonAvailable:common.length,metrics:tally(summary),sameAvailability:tally(commonSummary),
        byMode:Object.fromEntries(Object.entries(byMode).map(([n,t])=>[n,tally(t)])),
        byKnownCount:Object.fromEntries(Object.entries(byCount).map(([n,t])=>[n,tally(t)])),
        unmatched,contradictoryGroups,
        matchedRecords:compared.map(x=>({sha:x.obs.sha,face:x.obs.face,saveCode:x.obs.saveCode,
            observed:x.obs.observed,knownOldBodyDiagonalMetres:x.obs.earlierDiagonalMetres??null,
            source:x.source}))};
}
score('earlierBoundedNetBands',oldGroup);
score('heldoutNet',held);
const localDisplayMatches=localWitnesses.filter(x=>x.display).length;
console.log(JSON.stringify({nativePredictionSha:digest(fs.readFileSync(predictions)),
    priorExcludedPartCount:oldHashes.size,localDisplayMatches,localWitnesses,scores},null,2));
