'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');

const [reader,legacy, ...files]=process.argv.slice(2);
assert.equal(files.length,6);
const OLE=require(path.resolve(reader,'src/container/ole'));
const MODERN=require(path.resolve(reader,'src/container/modern'));
const {loadReader}=require(path.resolve(legacy,'native_sphere_core.cjs'));
const api=loadReader(reader);
const familySet=new Set(['Definition','CMgr','Header2','CMgrHdr2','Config-0','Config-0-ModelHeader',
    'Config-0-Properties','Config-0-Properties.xml','ISolidWorksInformation','ISolidWorksInformation.xml',
    'ModelStamps','SwDocContentMgrInfo']);
const shortName=n=>n.split('/').at(-1).replace(/^\x05/,'');
const digest=b=>createHash('sha256').update(b).digest('hex');
const pyth=Math.sqrt(12),tau=2*Math.PI;

function source(raw){
    const ole=MODERN.isOLE2(raw)?OLE.read(raw):null;
    const entries=ole?ole.entries:MODERN.readDirectory(raw);
    assert(entries);
    const metadata=new Map();
    for(const e of entries){
        const family=shortName(e.name);
        if(!familySet.has(family))continue;
        assert(!metadata.has(family));
        const payload=ole?Buffer.from(ole.stream(e)):
            Z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(1,e.size)});
        if(!ole){assert.equal(payload.length,e.size);assert.equal(MODERN.crc32(payload),e.crc);}
        metadata.set(family,payload);
    }
    return metadata;
}

const forms={
    newFull:q=>.05/(6+1.6*q), newSplit:q=>.025/(6+1.6*q),
    oldFull:q=>.025/q, oldSplit:q=>.0125/q
};
function bounds(U,V){
    function sag(a,n){return 2*Math.sin(a/(4*n))**2;}
    return {normalizedChord:[Math.max(sag(tau,U),sag(Math.PI,V)),Math.min(sag(tau,U-1),sag(Math.PI,V-1))],
        stepRadians:[Math.max(tau/U,Math.PI/V),Math.min(tau/(U-1),Math.PI/(V-1))]};
}
function inRange(x,r){return x>=r[0]&&x<r[1];}
function predict(q,form){
    const t=pyth*forms[form](q),step=4*Math.asin(Math.sqrt(t/2));
    return [Math.ceil(tau/step),Math.ceil(Math.PI/step)];
}
function enumerate(r,end){
    return Object.fromEntries(Object.entries(forms).map(([name,f])=>[name,Array.from({length:end},(_,i)=>i+1)
        .filter(q=>inRange(pyth*f(q),r))]));
}

function windows(b){
    const classes=new Map(), intervals=[];
    const signature=Buffer.from([255,255,1,0]);
    for(let at=b.indexOf(signature);at!==-1;at=b.indexOf(signature,at+1)){
        if(at+6>b.length)continue;
        const n=b.readUInt16LE(at+4),end=at+6+n;
        if(n<4||end>b.length)continue;
        const name=b.toString('latin1',at+6,end);
        if(!/^[A-Za-z_][A-Za-z0-9_]+$/.test(name))continue;
        classes.set(name,classes.has(name)?null:end);
        intervals.push([at,end,'class declaration']);
    }
    const textPattern=/(?:[\x20-\x7e]\x00){7,}|[\x20-\x7e]{9,}/g;
    for(const t of b.toString('latin1').matchAll(textPattern))intervals.push([t.index,t.index+t[0].length,'text']);
    const markers=[['head',0,0,Math.min(b.length,32768)]];
    for(const [key,point] of classes)
        if(point!==null)markers.push([key,point,Math.max(0,point-48),Math.min(b.length,point+196)]);
    return {markers,intervals,referencePlaneWord:classes.get('moTransRefPlaneData_c')??null};
}
const encodings=[
    ['u8',1,(b,i)=>b[i]],['u16le',2,(b,i)=>b.readUInt16LE(i)],['u32le',4,(b,i)=>b.readUInt32LE(i)],
    ['f32le',4,(b,i)=>b.readFloatLE(i)],['f64le',8,(b,i)=>b.readDoubleLE(i)]
];
function sourceCandidates(metadata,U,V,R){
    const out=new Map(),checked={};
    const {normalizedChord,stepRadians}=bounds(U,V);
    const q = enumerate(normalizedChord,105);
    for(const [family,b] of metadata){
        const {markers,intervals,referencePlaneWord}=windows(b);
        checked[family]={bytes:b.length,headBytes:markers[0][3],classAnchors:markers.length-1,
            planeRecordU32:referencePlaneWord!==null&&referencePlaneWord+20<=b.length?
                b.readUInt32LE(referencePlaneWord+16):null};
        for(const [label,origin,start,end] of markers)
            for(const [codec,w,read] of encodings)
                for(let off=start;off+w<=end;off++){
                    const value=read(b,off), kinds=[];
                    if(!Number.isFinite(value)||value<=0)continue;
                    if(value===U)kinds.push('literal U intervals');
                    if(value===V)kinds.push('literal V intervals');
                    if(value===V+1)kinds.push('literal V levels');
                    for(const [model, qs] of Object.entries(q)){
                        if(qs.includes(value))kinds.push(model+' integral Q');
                        if(codec==='f32le'||codec==='f64le'){
                            const round=codec==='f32le'?Math.fround:v=>v;
                            if(qs.some(n=>value===round(n/100)))kinds.push(model+' fraction Q');
                        }
                    }
                    if(codec==='f32le'||codec==='f64le'){
                        for(const [n,d] of [['metres',value/R],['millimetres',value/1000/R],
                            ['fraction of radius',value],['fraction of part diagonal',value*pyth]])
                            if(inRange(d,normalizedChord))kinds.push('chord '+n);
                        if(inRange(value,stepRadians))kinds.push('step radians');
                        if(inRange(value*Math.PI/180,stepRadians))kinds.push('step degrees');
                    }
                    if(!kinds.length)continue;
                    const role=intervals.find(([a,z])=>a<off+w&&z>off)?.[2]??null;
                    for(const kind of kinds){
                        const key=[family,label,off-origin,codec,kind].join('|');
                        out.set(key,{offset:off,value,role});
                    }
                }
    }
    return {candidates:out,checked};
}
const filesWithKnownObservedGrids=[
    ['4811427e99a684c8076a502f433c06c6887e1205bbe836d7c9acceb226471ca7',68,34],
    ['03b72028c5a3169a2af63cb3da896f5df1546641f6a660f583d27e39431a36a1',68,34],
    ['55877f0df36b5bd8d2951d16d3263e65a12b7eac2094bb8374131783242b7805',68,34],
    ['2c9f6a7950235a52e7dd9a8d11717c9c6ae859321ac005e697c0dff3342ed3ac',68,34],
    ['c8d5882c9abda0060f70875b034110314b549168fb22f61a0cd8cb6919920b97',68,34],
    ['9cf43f08425054481a5f8440b8e7d51cfc88075849bfa38b159a1b68f0b2d840',129,65]
];
const records=files.map((f,i)=>{
    const raw=fs.readFileSync(f);
    const [sha,U,V]=filesWithKnownObservedGrids[i];assert.equal(digest(raw),sha);
    const {S,schema,partition}=api.sphere(raw);
    const data=source(raw);
    const {candidates,checked}=sourceCandidates(data,U,V,S.r);
    const range=bounds(U,V),normalized=range.normalizedChord;
    const def=data.get('Definition');assert(def&&def.length>=12);
    const definitionWords=[0,4,8].map(i=>def.readUInt32LE(i));
    const gridFrom=q=>Object.fromEntries(Object.keys(forms).map(f=>[f,predict(q,f)]));
    const word=definitionWords[0], box=pyth*S.r;
    const denominatorControls=Object.fromEntries([-4,-2,0,2,4].map(shift=>{
        const denominator=word+shift, full=.05*box/denominator;
        const stepAt=d=>4*Math.asin(Math.sqrt(d/(2*S.r)));
        const counts=(d,round=Math.ceil)=>[tau,Math.PI].map(span=>round(span/stepAt(d)));
        return [shift,{numerator:.05,denominator,fullChordMetres:full,splitChordMetres:full/2,
            fullCounts:counts(full),splitCounts:counts(full/2),splitNearestCounts:counts(full/2,Math.round),
            splitMatching:counts(full/2).every((n,k)=>n===[U,V][k])}];
    }));
    return {publicRow:{sha,schema,partition,radiusMetres:S.r,tightBoxDiagonalMetres:pyth*S.r,gridWitness:[U,V],
        toleranceModel:{normalizedChordRange:normalized,chordRangeMetres:normalized.map(x=>x*S.r),
            stepRangeRadians:range.stepRadians,integerQuality1Through105:enumerate(normalized,105),
            integerQuality1Through400WithoutAPILimit:enumerate(normalized,400),
            frozenNewQ46:predict(46,'newSplit'),frozenOldQ40:predict(40,'oldSplit'),
            newFullQ105:predict(105,'newFull'),newSplitQ105:predict(105,'newSplit')},
        definition:{firstThreeU32LE:definitionWords,gridsFromWord0:gridFrom(definitionWords[0]),
            gridsFromWord8:gridFrom(definitionWords[2]),denominatorControls},
        metadata:checked,candidateAddressCount:candidates.size},candidates};
});
function shared(indices){
    const rows=indices.map(i=>records[i].candidates),matched=[];
    for(const [key,v] of rows[0]){
        if(!rows.every(r=>r.has(key)))continue;
        matched.push({key,fields:rows.map(r=>r.get(key))});
    }
    return matched.sort((a,b)=>a.key.localeCompare(b.key));
}
const known68=shared([0,1,2,3,4]),differentGrid=shared([0,1,2,3,4,5]),byControl=[];
const allNew=shared([1,2,3,4]),legacyAgainstOld=shared([0,5]);
for(let i=0;i<5;i++){
    const comparable=shared([i,5]);
    byControl.push({grid68:records[i].publicRow.sha,count:comparable.length,matches:comparable});
}

console.log(JSON.stringify({inputScope:'Native Partition plus named metadata streams. Display caches not opened.',
    model:{tightSphereBoxDiagonalFactor:pyth,qualityAPIMaximum:105,windowHeadMaximumBytes:32768,
        uniqueLiteralClassWindowBytes:[-48,196]},
    records:records.map(x=>x.publicRow),
    candidateMatching:{known68,allNew,differentGrid,legacyAgainstOld,byControl}},null,2));
