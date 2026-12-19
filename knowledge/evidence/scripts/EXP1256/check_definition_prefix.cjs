'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const Z=require('node:zlib');
const {createHash}=require('node:crypto');

const [reader,intervalJSON,primitiveJSON,originalPublic,...roots]=process.argv.slice(2);
const OLE=require(path.resolve(reader,'src/container/ole'));
const MODERN=require(path.resolve(reader,'src/container/modern'));
const digest=b=>createHash('sha256').update(b).digest('hex');
const counts=new Map(),rows=new Map(),publicSupplement=new Map();
const add=(m,k)=>m.set(k,(m.get(k)??0)+1);
const histogram=m=>[...m].sort((a,b)=>b[1]-a[1]||String(a[0]).localeCompare(String(b[0])));

function prefix(raw){
    const ole=MODERN.isOLE2(raw)?OLE.read(raw):null;
    const entries=ole?ole.entries:MODERN.readDirectory(raw);
    if(!entries)return null;
    const e=entries.find(e=>/^(?:Contents\/)?Definition$/.test(e.name));
    if(!e)return null;
    const data=ole?Buffer.from(ole.stream(e)):
        Z.inflateRawSync(raw.subarray(e.dataStart,e.dataStart+e.compSize),{maxOutputLength:Math.max(e.size,1)});
    if(!ole){assert.equal(data.length,e.size);assert.equal(MODERN.crc32(data),e.crc);}
    if(data.length<12)return null;
    return [0,4,8].map(i=>data.readUInt32LE(i));
}
const knownDocuments=new Set();
let requested=0;
for(const root of roots){
    const files=fs.statSync(root).isDirectory()?fs.readdirSync(root,{recursive:true}).map(p=>path.join(root,p)):[root];
    for(const f of files.sort()){
        if(!/\.sldprt$/i.test(f))continue;
        requested++;
        const raw=fs.readFileSync(f),h=digest(raw);
        if(knownDocuments.has(h))continue;
        knownDocuments.add(h);
        try{
            const v=prefix(raw);
            if(!v)continue;
            rows.set(h,v);
            add(counts,v.join(','));
        }catch{}
    }
}

const rawCases=JSON.parse(fs.readFileSync(intervalJSON)).rows;
const allowed=rawCases.flatMap(file=>file.bodies.filter(b=>b.box?.bounded&&typeof b.lo==='number'&&
    typeof b.hi==='number'&&Number.isFinite(b.lo)&&Number.isFinite(b.hi)&&b.lo<b.hi&&b.box.diagonal>0&&b.faces?.length)
    .map(b=>[file.file,file.code,b]));
const testValues={
    head0:([a])=>a,head8:([,,c])=>c
};
const chordModels={
    newFull:q=>.05/(6+1.6*q),newSplit:q=>.025/(6+1.6*q),
    directDenominator:q=>.05/q,oldFull:q=>.025/q,oldSplit:q=>.0125/q
};
const cases=[],testCounts={},denominatorControls={},denominatorByPrefix={},roundingControls={},
    exactCountFromWord0={faces:0,matchedFaces:0,matchedBodies:0,belowChord:0,aboveChord:0},exactIntervalAvailability={eligibleBodies:allowed.length,joinedBodies:0};
for(const [sha,saveCode,b] of allowed){
    const pre=rows.get(sha);
    if(!pre)continue;
    exactIntervalAvailability.joinedBodies++;
    const d=b.box.diagonal;
    const qualityChecks={};
    for(const [field,take] of Object.entries(testValues)){
        const q=take(pre);
        for(const [formula,f] of Object.entries(chordModels)){
            const test=field+' '+formula,k=testCounts[test]??={numericRange1to105:0,fitsInRange1to105:0,unboundedFits:0};
            const accepted=q>=1&&q<=105;
            const candidate=q>0?f(q)*d:null,passes=candidate!==null&&candidate>=b.lo&&candidate<b.hi;
            k.numericRange1to105+=Number(accepted);
            k.fitsInRange1to105+=Number(accepted&&passes);
            k.unboundedFits+=Number(passes);
            qualityChecks[test]={candidateMetres:candidate,accepted,passes};
        }
    }
    const denominators={fromWord0:[.05,pre[0]],frozenNew46:[.05,6+1.6*46],frozenOld40:[.025,40],
        subtract4:[.05,pre[0]-4],subtract2:[.05,pre[0]-2],add2:[.05,pre[0]+2],add4:[.05,pre[0]+4],
        word4:[.05,pre[1]],word8:[.05,pre[2]]};
    const baselineChecks={};
    for(const [name,[numerator,denominator]] of Object.entries(denominators)){
        const measured=denominator>0?d*numerator/denominator:null;
        const fits=measured!==null&&measured>=b.lo&&measured<b.hi;
        baselineChecks[name]={numerator,denominator,metres:measured,fits};
        const c=denominatorControls[name]??=0;
        denominatorControls[name]=c+Number(fits);
    }
    const chosen=baselineChecks.fromWord0.metres;
    const exactSectors=b.faces.map(f=>Math.PI/(2*Math.asin(Math.sqrt(chosen/(2*f.r)))));
    const observed=b.faces.map(f=>f.n);
    const directChecks={observed};
    for(const rounding of ['ceil','floor','round']){
        const predicted=exactSectors.map(n=>Math[rounding](n));
        const match=predicted.filter((p,k)=>p===observed[k]).length;
        const all=match===predicted.length;
        const c=roundingControls[rounding]??={matchedBodies:0,matchedFaces:0};
        c.matchedBodies+=Number(all);
        c.matchedFaces+=match;
        directChecks[rounding]={predicted,match,all};
    }
    assert.equal(directChecks.ceil.all,baselineChecks.fromWord0.fits);
    exactCountFromWord0.faces+=observed.length;
    exactCountFromWord0.matchedFaces+=directChecks.ceil.match;
    exactCountFromWord0.matchedBodies+=Number(directChecks.ceil.all);
    exactCountFromWord0.belowChord+=Number(chosen<b.lo);
    exactCountFromWord0.aboveChord+=Number(chosen>=b.hi);
    const group=denominatorByPrefix[pre.join(',')]??={bodies:0,storedFits:0,frozen46Fits:0};
    group.bodies++;
    group.storedFits+=Number(baselineChecks.fromWord0.fits);
    group.frozen46Fits+=Number(baselineChecks.frozenNew46.fits);
    cases.push({sha,saveCode,body:b.body,boxDiagonalMetres:d,chordRangeMetres:[b.lo,b.hi],
        prefix:pre,qualityChecks,baselineChecks,directChecks});
}
const limitsBySecond={},log2Test={readableNonzero:0,exact:0,exceptions:[]};
const rangeByFirst=new Map();
for(const [sha,[first,second,third]] of rows){
    const entry=limitsBySecond[second]??={count:0,firstRange:[first,first]};
    entry.count++;
    entry.firstRange=[Math.min(entry.firstRange[0],first),Math.max(entry.firstRange[1],first)];
    if(!rangeByFirst.has(first))rangeByFirst.set(first,new Set());
    rangeByFirst.get(first).add(second);
    if(first>0){
        log2Test.readableNonzero++;
        if(Math.floor(Math.log2(first))===second)log2Test.exact++;
        else log2Test.exceptions.push({sha,words:[first,second,third]});
    }
}
const sameFirstDifferentSecond=[...rangeByFirst].filter(([,seconds])=>seconds.size>1)
    .map(([first,seconds])=>[first,[...seconds].sort((a,b)=>a-b)]).sort((a,b)=>a[0]-b[0]);
const derivedBucket=first=>first<=7?0:Math.floor(Math.log2(first-7));
const inferredRule={matches:0,exceptions:[]};
for(const [sha,[first,second,third]] of rows){
    if(derivedBucket(first)===second)inferredRule.matches++;
    else inferredRule.exceptions.push({sha,words:[first,second,third],prediction:derivedBucket(first)});
}
let supplementOverlap=0,supplementReadErrors=0;
for(const name of fs.readdirSync(originalPublic,{recursive:true}).sort()){
    if(!/\.sldprt$/i.test(name))continue;
    const raw=fs.readFileSync(path.join(originalPublic,name)),sha=digest(raw);
    if(knownDocuments.has(sha)){supplementOverlap++;continue;}
    if(publicSupplement.has(sha))continue;
    try{
        const v=prefix(raw);
        if(v)publicSupplement.set(sha,{sha,words:v,derivedBucket:derivedBucket(v[0]),matches:derivedBucket(v[0])===v[1]});
        else supplementReadErrors++;
    }catch{supplementReadErrors++;}
}
const primitives=JSON.parse(fs.readFileSync(primitiveJSON));
const primitiveChecks=[...primitives.training,...primitives.primitiveHoldout].map(p=>{
    const prefix=rows.get(p.file);
    assert(prefix&&prefix[0]>0);
    const axes=p.family==='cone'?1:2,tolerance=.05*p.diagonalMetres/(prefix[0]*axes);
    const predicted=p.radiiAndSpans.map(([r,span])=>Math.ceil(span/(4*Math.asin(Math.sqrt(tolerance/(2*r))))));
    return {sha:p.file,family:p.family,definitionPrefix:prefix,nativeBoxDiagonalMetres:p.diagonalMetres,
        observedIntervals:p.observed,predictedIntervals:predicted,toleranceMetres:tolerance,
        matches:predicted.length===p.observed.length&&predicted.every((v,k)=>v===p.observed[k])};
});
const limit=30;
console.log(JSON.stringify({inputPathCount:requested,uniqueFiles:knownDocuments.size,readableDefinition:rows.size,
    topDefinitionPrefixTriples:histogram(counts).slice(0,limit),distinctPrefixTriples:counts.size,
    limitsBySecond,log2Test,sameFirstDifferentSecond,inferredRule,
    publicSupplement:{overlap:supplementOverlap,readErrors:supplementReadErrors,
        matches:[...publicSupplement.values()].filter(p=>p.matches).length,files:[...publicSupplement.values()]},
    primitiveChecks,testCounts,denominatorControls,denominatorByPrefix,roundingControls,exactCountFromWord0,
    exactIntervalAvailability,cases},null,2));
