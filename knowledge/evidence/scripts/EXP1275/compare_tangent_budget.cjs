'use strict';

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const zlib=require('node:zlib'),{createHash}=require('node:crypto'),{execFileSync}=require('node:child_process');
const [reader,es,...inputs]=process.argv.slice(2),sep=inputs.indexOf('--');
assert(sep>=0);
const sphereFiles=inputs.slice(0,sep),roots=inputs.slice(sep+1);
const evidence=(experiment,n)=>path.resolve(es,experiment,n);
const packed=(experiment,n)=>JSON.parse(execFileSync('xz',['-dc',evidence(experiment,n)],
    {maxBuffer:32*1024*1024}));
const digest=b=>createHash('sha256').update(b).digest('hex');
const M=require(path.resolve(reader,'src/container/modern'));
const O=require(path.resolve(reader,'src/container/ole'));
const H=require(path.resolve(reader,'src/container/history'));
const P=require(path.resolve(reader,'src/parasolid/partition'));
const {build}=require(path.resolve(reader,'src/brep/native'));
const G=require(path.resolve(reader,'src/geom/eval'));
const {edgePath}=require(path.resolve(reader,'src/brep/volume'));
const api=require(evidence('EXP1246','native_sphere_core.cjs')).loadReader(reader);
const anchor=Buffer.from('303da383c527ce11bfd400400513bb57','hex');
const geometries={
    innerSag:q=>4*Math.asin(Math.sqrt(q/2)),
    smallAngle:q=>Math.sqrt(8*q),
    outerTangent:q=>4*Math.asin(Math.sqrt(q/(2*(1+q)))),
};
const closers={
    innerSag:(r,n)=>2*r*Math.sin(Math.PI/(2*n))**2,
    smallAngle:(r,n)=>r*(Math.PI/n)**2/2,
    outerTangent:(r,n)=>r*(1/Math.cos(Math.PI/n)-1),
};
const codec={inflateRaw:zlib.inflateRawSync,inflate:zlib.inflateSync};
function metadata(raw){
    const ole=M.isOLE2(raw)?O.read(raw):null;
    const entries=ole?ole.entries:M.readDirectory(raw);
    assert(entries);
    const names=entries.map(e=>e.name);
    const read=n=>{
        const e=entries.find(x=>x.name===n);
        assert(e);
        if(ole)return Buffer.from(ole.stream(e));
        assert(e.size<=128*1024*1024);
        const b=zlib.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),
            {maxOutputLength:Math.max(1,e.size)});
        assert.equal(b.length,e.size);assert.equal(M.crc32(b),e.crc);
        return b;
    };
    const def=read(names.find(n=>/^(?:Contents\/)?Definition$/.test(n)));
    const identifier=def.indexOf(anchor),qualityOffset=0;
    assert([16,20].includes(identifier));
    assert.equal(def.indexOf(anchor,identifier+16),-1);
    const history=H.saved(names,read);
    assert(!history.error);
    return {ole:Boolean(ole),names,read,def,identifier,qualityOffset,
        code:history.version,lastHistory:history.history.at(-1)?.version??null,
        displayWriter:M.displayListsVersion(Object.fromEntries(names.map(n=>[n,null])))};
}
function check(r,t,angularSweeps,name){
    const step=geometries[name](t/r);
    return angularSweeps.map(a=>Math.ceil(a/step));
}
function withControls(r,t,sw,name){
    const stepRadians=geometries[name](t/r);
    return {
        stepRadians,intervalQuotients:sw.map(a=>a/stepRadians),
        intervals:check(r,t,sw,name),
        f32Tolerance:check(r,Math.fround(t),sw,name),
        f32ToleranceAndRadius:check(Math.fround(r),Math.fround(t),sw,name),
    };
}
const bounds=(r,n,name)=>[closers[name](r,n),closers[name](r,n-1)];
const sw=[2*Math.PI,Math.PI];
const frozen=packed('EXP1266','sphere-definition-scale.json.xz');
const observed=new Map(frozen.rows.map(q=>[q.sha,q]));
const sphereRows=[];
for(const f of sphereFiles){
    const raw=fs.readFileSync(f),sha=digest(raw),prior=observed.get(sha);
    assert(prior&&observed.delete(sha));
    const meta=metadata(raw),W=meta.def.readUInt32LE(meta.qualityOffset);
    const {S,schema}=api.sphere(raw),r=S.r,extents={diagonal:Math.sqrt(12)*r,maximumExtent:2*r};
    assert.equal(W,prior.denominator);assert.equal(meta.identifier,prior.identifierOffset);
    assert.equal(r,prior.radiusMetres);assert.equal(meta.code,prior.namespaceSaveCode);
    assert.equal(meta.displayWriter,prior.namespaceDisplayWriter);
    const byLength={};
    for(const [kind,extent] of Object.entries(extents)){
        const t=.025*extent/W;
        byLength[kind]={toleranceMetres:t,byError:
            Object.fromEntries(Object.keys(geometries).map(n=>[n,withControls(r,t,sw,n)]))};
    }
    const toleranceRanges=Object.fromEntries(Object.keys(geometries).map(n=>{
        const [a,b]=prior.observed;
        const lo=[closers[n](r,a),closers[n](r,2*b)];
        const hi=[closers[n](r,a-1),closers[n](r,2*(b-1))];
        return [n,[Math.max(...lo),Math.min(...hi)]];
    }));
    const denominatorControls={};
    for(const at of [0,4,8,12]){
        const w=meta.def.readUInt32LE(at);
        denominatorControls[at]={word:w,maximumExtentOuter:w?check(r,.025*extents.maximumExtent/w,sw,'outerTangent'):null,
            diagonalInner:w?check(r,.025*extents.diagonal/w,sw,'innerSag'):null};
    }
    const branch=meta.ole&&meta.identifier===16?'maximumExtent':'diagonal';
    const branchRule=branch==='maximumExtent'?'outerTangent':'innerSag';
    sphereRows.push({sha,schema,saveCode:meta.code,displayWriter:meta.displayWriter,
        definitionPrefix:[0,4,8,12].map(p=>meta.def.readUInt32LE(p)),
        identifierOffset:meta.identifier,radiusMetres:r,observed:prior.observed,
        extentsMetres:extents,toleranceRangesMetres:toleranceRanges,byLength,denominatorControls,
        conditionalTrial:{branch,branchRule,intervals:byLength[branch].byError[branchRule].intervals}});
}
assert.equal(observed.size,0);

const older=new Map();
const defs=packed('EXP1256','definition-controls.json.xz');
const oldestCases=defs.cases.filter(q=>q.saveCode<=4700);
for(const q of oldestCases){
    if(!older.has(q.sha))older.set(q.sha,[]);
    older.get(q.sha).push(q);
}
const intervals=packed('EXP972','checked.json.xz');
const faceWitness=new Map(intervals.rows.filter(q=>older.has(q.file))
    .map(q=>[q.file,new Map(q.bodies.map(t=>[t.body,t]))]));
const originalBoxScript=fs.readFileSync(evidence('EXP972','check_base_chord_intervals.cjs'),'utf8');
assert.equal(digest(originalBoxScript),'cb0c4e9b700c8ff2d4763641841a71e5fcff3de1e40065bbef26028bd4998e9f');
const start=originalBoxScript.indexOf(' function box(M,body){');
const end=originalBoxScript.indexOf('\nfunction safeInterval',start);
assert(start>=0&&end>start);
const box=new Function('G','edgePath',originalBoxScript.slice(start,end)
    .replace('bounded,diagonal:Math.hypot(...dims)','bounded,diagonal:Math.hypot(...dims),maximumExtent:Math.max(...dims)')
    +'\nreturn box;')(G,edgePath);
const cylinderRows=[];
function nativeOnly(raw,meta){
    const s={};
    for(const name of meta.names)if(/(?:^|\/)(?:Header2|Config-\d+-(?:Partition|ModelHeader|GhostPartition|FeatureBodies\/LocalBodies))$/.test(name))
        s[name]=meta.read(name);
    const primary=P.extractPrimary(raw,s,codec),model=P.assemble(s,primary.name,codec,{}).parsed;
    assert(!model.error);
    return build(model);
}
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f)),sha=digest(raw),cases=older.get(sha);
    if(!cases)continue;
    older.delete(sha);
    const meta=metadata(raw),W=meta.def.readUInt32LE(meta.qualityOffset),model=nativeOnly(raw,meta);
    for(const q of cases){
        const body=faceWitness.get(sha).get(q.body);
        const extent=box(model,q.body),{diagonal,maximumExtent}=extent;
        assert(extent.bounded);assert.equal(diagonal,q.boxDiagonalMetres);
        assert.equal(q.prefix[0],W);assert.equal(q.saveCode,meta.code);
        for(const face of body.faces){
            const match=model.faces.find(n=>n.body===q.body&&n.id===face.face);
            assert(match&&match.surface.type==='cylinder');assert.equal(match.surface.r,face.r);
        }
        const comparison={};
        for(const [metric,length] of Object.entries({diagonal,maximumExtent})){
            const t=.05*length/W;
            comparison[metric]={toleranceMetres:t,byError:Object.fromEntries(Object.keys(geometries).map(name=>{
                const rows=body.faces.map(f=>({
                    radiusMetres:f.r,observed:f.n,
                    predicted:check(f.r,t,[2*Math.PI],name)[0],
                    acceptedToleranceMetres:bounds(f.r,f.n,name),
                }));
                return [name,{matches:rows.every(f=>f.observed===f.predicted),faces:rows}];
            }))};
        }
        cylinderRows.push({sha,body:q.body,saveCode:meta.code,displayWriter:meta.displayWriter,
            definitionPrefix:[0,4,8,12].map(p=>meta.def.readUInt32LE(p)),identifierOffset:meta.identifier,
            byLength:comparison});
    }
}
assert.equal(older.size,0);
const shapeModel=(s,k,n)=>s.byLength[k].byError[n].intervals.every((v,i)=>v===s.observed[i]);
function score(table,check){
    const counts={};
    for(const k of ['diagonal','maximumExtent']){
        counts[k]={};
        for(const n of Object.keys(geometries))counts[k][n]=table.filter(s=>check(s,k,n)).length;
    }
    return counts;
}
const oldParts={checked:0,nativeReadable:0,unreadable:0};
const nativeSphereCensus=[];
const scoped=new Set();
for(const root of roots)for(const f of fs.readdirSync(root,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(f)||f.split(path.sep).includes('not-a-part'))continue;
    const raw=fs.readFileSync(path.join(root,f)),sha=digest(raw);
    if(scoped.has(sha))continue;
    scoped.add(sha);
    const ole=M.isOLE2(raw)?O.read(raw):null;
    const entries=ole?ole.entries:M.readDirectory(raw);
    if(!entries)continue;
    const keys=entries.map(e=>e.name);
    const readCodes=re=>[...new Set(keys.flatMap(k=>[...k.matchAll(re)].map(m=>+m[1])))];
    const saves=readCodes(/(?:^|\/)_MO_VERSION_(\d+)(?:\/|$)/g);
    const writers=readCodes(/(?:^|\/)_DL_VERSION_(\d+)(?:\/|$)/g);
    if(!saves.some(c=>3400<=c&&c<=4700)&&!writers.some(c=>3400<=c&&c<=4100))continue;
    oldParts.checked++;
    try {
        const meta=metadata(raw),model=nativeOnly(raw,meta);
        const spheres=model.faces.filter(f=>f.surface.type==='sphere');
        oldParts.nativeReadable++;
        if(spheres.length){
            nativeSphereCensus.push({sha,saveCode:meta.code,displayWriter:meta.displayWriter,
                identifierOffset:meta.identifier,sphereFaces:spheres.length,
                fullSpheres:spheres.filter(f=>f.loops.every(l=>l.coedges.length===0)).length});
        }
    }catch{oldParts.unreadable++;}
}
const counts={
    spheres:score(sphereRows,shapeModel),
    cylindersByCode:Object.fromEntries([...new Set(cylinderRows.map(x=>x.saveCode))].sort((a,b)=>a-b)
        .map(c=>[c,score(cylinderRows.filter(x=>x.saveCode===c),(s,k,n)=>s.byLength[k].byError[n].matches)])),
};
const redact={counts,nativeSphereCensus:{...oldParts,rows:nativeSphereCensus.sort((a,b)=>a.sha.localeCompare(b.sha))},
    sphereRows:sphereRows.sort((a,b)=>a.sha.localeCompare(b.sha)),
    cylinderRows:cylinderRows.sort((a,b)=>a.sha.localeCompare(b.sha)||a.body-b.body).map(q=>({
        sha:q.sha,body:q.body,saveCode:q.saveCode,displayWriter:q.displayWriter,identifierOffset:q.identifierOffset,
        byLength:Object.fromEntries(Object.entries(q.byLength).map(([kind,x])=>[kind,Object.fromEntries(
            Object.entries(x.byError).map(([law,r])=>[law,{matches:r.matches,
                faces:r.faces.map(f=>[f.observed,f.predicted])}]))]))
    }))};
console.log(JSON.stringify(redact,null,2));
